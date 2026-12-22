"""Tren: TCDD tarzı 2-8-0 (1D) buharlı lokomotif + üç dingilli tender + iki vagon; TRAIN_STEPS'in 25 görünümü (0..24).

Yerel eksen: X öne (+x, ekranda sağa), orta y=0, z=0 ray üstü. Lokomotif X 0..10.35, tender -6..-0.35, vagonlar daha geride.
build(step, camp) o adıma kadar biten işleri ve o günün iş ortamını (kriko, iskele, sökük parça, takım) kurar."""
import math, random
from geo import *
import geo, stock, camp
from camp import model, sandbag, corr_sheet, drape, text, anchor, lamp, FXP

RZ = 0.275                    # ray üstü yüksekliği (m)
T = {}
AX = [1.9, 3.4, 4.9, 6.4]     # bağlı dingiller
RD, RP = 0.69, 0.42           # bağlı / ön tekerlek yarıçapı
XP = 9.15                     # ön (kılavuz) dingil
ZB, RB = 2.30, 0.80           # kazan ekseni ve yarıçapı
CA, CR = 2.55, 0.30           # krank açısı, yarıçapı
STEP = 0
PROPS = []                    # yalnız iş ortamı nesneleri (kalkış katmanında gizlenir)


def tmats():
    M = T
    if M:
        return
    M["crust"] = mat_worn("t_crust", ("rusty_metal_02", 1.2, (0.5, 0.4, 0.35)), ("rust_coarse_01", 1.0, (0.55, 0.42, 0.35)), 0.5, rough=0.95, bump=1.0, dust=0.6)
    M["scraped"] = mat_worn("t_scraped", (0.115, 0.085, 0.07), ("rusty_metal_02", 1.0, (0.55, 0.43, 0.37)), 0.5, edge=0.2, rough=0.62, metal=0.45, dust=0.2, bump=0.7, scale=3.4, soft=0.17, streak=0.6)
    M["primer"] = mat_worn("t_primer", (0.2, 0.05, 0.03), amount=0.16, edge=0.35, streak=0.3, rough=0.72, dirt=0.4, dust=0.1)
    M["gprimer"] = mat_worn("t_gprimer", (0.17, 0.18, 0.175), amount=0.16, edge=0.35, rough=0.7, dirt=0.4, dust=0.1)
    M["black"] = mat_worn("t_black", (0.02, 0.02, 0.021), amount=0.2, edge=0.5, streak=0.4, rough=0.36, metal=0.0, dirt=0.35, dust=0.28, coat=0.15)
    M["soot"] = mat_worn("t_soot", (0.013, 0.012, 0.012), amount=0.2, edge=0.3, rough=0.75, dust=0.35)
    M["red"] = mat_worn("t_red", (0.2, 0.016, 0.011), amount=0.2, edge=0.35, rough=0.45, dirt=0.5, dust=0.1)
    M["armor"] = mat_worn("t_armor", (0.12, 0.128, 0.122), ("rusty_metal_02", 1.0, (0.55, 0.42, 0.36)), 0.34, edge=0.4, streak=0.6, rough=0.52, metal=0.45, dirt=0.4, dust=0.15)
    M["armor2"] = mat_worn("t_armor2", (0.088, 0.098, 0.07), ("rusty_metal_02", 1.0, (0.55, 0.42, 0.36)), 0.36, edge=0.45, streak=0.6, rough=0.6, metal=0.1, dirt=0.4, dust=0.2)
    M["armor3"] = mat_worn("t_armor3", (0.15, 0.14, 0.13), ("rust_coarse_01", 1.0, (0.45, 0.33, 0.28)), 0.46, edge=0.3, streak=0.7, rough=0.6, metal=0.3, dirt=0.4, dust=0.15)
    M["steel"] = mat_steel("t_steel", (0.46, 0.45, 0.44), 0.3, 0.2)
    M["steel_old"] = mat_steel("t_steel_old", (0.2, 0.19, 0.18), 0.45, 0.8)
    M["brass"] = mat_steel("t_brass", (0.58, 0.38, 0.11), 0.28, 0.12)
    M["copper"] = mat_steel("t_copper", (0.5, 0.2, 0.09), 0.34, 0.2)
    M["weld"] = mat_flat("t_weld", (0.42, 0.4, 0.38), 0.32, 0.9, var=0.45, scale=60)
    M["brick_f"] = mat_worn("t_brick", (0.42, 0.2, 0.1), ("dirt", 0.8, (0.8, 0.7, 0.6)), 0.3, rough=0.95, under_metal=0.0)
    M["white"] = mat_worn("t_white", (0.55, 0.53, 0.48), amount=0.2, rough=0.6)
    M["lens"] = mat_flat("t_lens", (0.35, 0.33, 0.28), 0.08, var=0.05)
    M["lens_on"] = mat_flat("t_lens_on", (1.0, 0.8, 0.5), 0.2, emit=26.0, var=0.0)
    M["fireglow"] = mat_flat("t_fire", (1.0, 0.32, 0.06), 0.6, emit=9.0, var=0.4)
    M["glass_g"] = mat_flat("t_gauge", (0.7, 0.68, 0.6), 0.2, var=0.05)
    for k in ("dark", "wood_dk", "plank", "wood", "wood_new", "rust", "rust_dk", "iron", "coal", "cable", "rope", "sand", "sand2", "canvas", "glass", "tarp_green", "canvas2", "tarp_blue"):
        M[k] = camp.MAT[k]


def finish(rust_until, prim_until=None, paint="black", prim="primer"):
    """Parçanın bu adımdaki yüzeyi: 0 pas kabuğu, sonra kazınmış, sonra astar, sonra boya."""
    if STEP == 0:
        return T["crust"]
    if STEP < rust_until:
        return T["scraped"]
    if prim_until is not None and STEP < prim_until:
        return T[prim]
    return T[paint]


# ------------------------------------------------------------------ delikli/ezik kabuk
def shell(g, x0, x1, prof, plen, holes=(), dents=(), nv=None, nu=None, seed=1, inner=None):
    """prof(s) -> (y, z, ny, nz), s = çevre uzunluğu (0..plen). holes: (x, s, yarıçap); dents: (x, s, yarıçap, derinlik)."""
    rs = random.Random(seed)
    nu = nu or max(6, int((x1 - x0) / 0.045)); nv = nv or max(12, int(plen / 0.05))
    ph = [[rs.uniform(0, 6.3) for _ in range(3)] for _ in holes]
    vs, dead = [], []
    for j in range(nv + 1):
        s = plen * j / nv
        y, z, ny, nz = prof(s)
        for i in range(nu + 1):
            x = x0 + (x1 - x0) * i / nu
            off = 0.0; rm = False
            for k, (hx, hs, hr) in enumerate(holes):
                dx, ds = x - hx, s - hs; d = math.hypot(dx, ds)
                if d > hr * 2.4:
                    continue
                a = math.atan2(ds, dx); r = hr * (1 + 0.24 * math.sin(3 * a + ph[k][0]) + 0.17 * math.sin(7 * a + ph[k][1]) + 0.1 * math.sin(13 * a + ph[k][2]))
                if d < r:
                    rm = True
                t = max(0.0, 1 - (d - r) / (hr * 0.8 + 0.04))
                off -= min(1.0, t) ** 2 * (0.055 + 0.03 * math.sin(9 * a + ph[k][0]))
            for (dx_, ds_, r_, dp) in dents:
                d = math.hypot(x - dx_, s - ds_) / r_
                if d < 1:
                    off -= dp * (1 - d * d) ** 1.5
            vs.append((x, y + ny * off, z + nz * off)); dead.append(rm)
    fs = []
    w = nu + 1
    for j in range(nv):
        for i in range(nu):
            q = (j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i)
            if sum(dead[k] for k in q) >= 2:
                continue
            fs.append(q)
    g.add(vs, fs)


def prof_circ(r, zc=ZB, a0=-PI / 2):
    """Çember kesit: s=0 altta; s artınca +y yüzünden tepeye çıkar."""
    def f(s):
        a = a0 + s / r
        return r * math.cos(a), zc + r * math.sin(a), math.cos(a), math.sin(a)
    return f, 2 * PI * r


def prof_fbox(w=0.80, z0=1.02, zc=ZB + 0.04):
    """Ocak kesiti: düz yanlar + yarım daire tepe; s=0 kamera tarafı alt."""
    h = zc - z0; L = 2 * h + PI * w

    def f(s):
        if s < h:
            return w - 0.02 * (1 - s / h), z0 + s, 1.0, 0.0
        if s > h + PI * w:
            return -w, zc - (s - h - PI * w), -1.0, 0.0
        a = (s - h) / w
        return w * math.cos(a), zc + w * math.sin(a), math.cos(a), math.sin(a)
    return f, L


def ang_s(deg, r=RB):
    """Yatay +y'den yukarı açı -> çevre uzunluğu (prof_circ)."""
    return r * (math.radians(deg) + PI / 2)


HOLES = [(5.2, 32, 0.17), (7.35, 8, 0.12), (6.75, 62, 0.21), (4.75, -4, 0.08), (5.85, 5, 0.06), (7.7, 42, 0.07)]     # mermi/şarapnel delikleri (X, açı, r)


def on_barrel(x, deg, r):
    a = math.radians(deg)
    return Vector((x, r * math.cos(a), ZB + r * math.sin(a))), Vector((0, math.cos(a), math.sin(a)))


def patch(g, x, deg, w, h, r, mat, rmat=None, th=0.014, step=0.075):
    """Kazan yüzeyine bükülmüş dikdörtgen yama levhası + çevre perçinleri."""
    n = 8; da = math.degrees(h / r)
    g.use(mat)
    vs = []
    for lift in (0.0, th):
        for j in range(n + 1):
            for i in (0, 1):
                p, _ = on_barrel(x - w / 2 + w * i, deg - da / 2 + da * j / n, r + lift); vs.append(p)
    fs = []
    b = 2 * (n + 1)
    for j in range(n):
        k = 2 * j
        fs += [(b + k, b + k + 1, b + k + 3, b + k + 2), (k, k + 2, b + k + 2, b + k), (k + 1, b + k + 1, b + k + 3, k + 3)]
    fs += [(0, b, b + 1, 1), (2 * n, 2 * n + 1, b + 2 * n + 1, b + 2 * n)]
    g.add(vs, fs)
    g.use(rmat or mat)
    m_ = max(2, int(w / step)); k_ = max(2, int(h / step))
    for i in range(m_ + 1):
        for q in (-1, 1):
            p, nn = on_barrel(x - w / 2 + 0.03 + (w - 0.06) * i / m_, deg + q * (da / 2 - math.degrees(0.03 / r)), r + th); g.rivet(p, nn, 0.0165)
    for j in range(1, k_):
        for q in (-1, 1):
            p, nn = on_barrel(x + q * (w / 2 - 0.03), deg - da / 2 + da * j / k_, r + th); g.rivet(p, nn, 0.0165)


# ------------------------------------------------------------------ lokomotif gövdesi
def boiler(B):
    S = STEP; rs = random.Random(4)
    cm = finish(12, None)                     # kaplama: 12'de siyah
    fb = finish(7, 12, "black", "gprimer")
    f, pl = prof_circ(RB)
    hs = [(x, ang_s(a), r) for (x, a, r) in HOLES] if S < 6 else []
    dn = [(4.6, ang_s(48), 0.55, 0.07), (6.1, ang_s(24), 0.45, 0.05), (7.6, ang_s(74), 0.5, 0.06)] if S < 12 else []
    # iç gövde (deliklerden görünen karanlık + çürük borular)
    g = Geo("b_core", T["dark"], parent=B); g.cyl((2.3, 0, ZB), (8.2, 0, ZB), RB - 0.13, n=28); g.flush()
    g = Geo("b_tubes_in", T["steel"] if S == 5 else T["rust"], parent=B)
    for k in range(18):
        p, _ = on_barrel(4.3, -10 + k * 7.5, RB - 0.1); g.cyl(p, (8.1, p.y, p.z), 0.026, n=7)
    g.flush()
    # gövde üç kuşak: her birinin çevre dikişi çift sıra perçinli
    g = Geo("barrel", cm, parent=B, sharp=50)
    for k, (a, b_) in enumerate(((4.2, 5.55), (5.55, 6.9), (6.9, 8.12))):
        ff, pp = prof_circ(RB + 0.012 * (k % 2)); shell(g, a, b_, ff, pp, [h for h in hs if a - 0.3 < h[0] < b_ + 0.3], dn, seed=5 + k)
    g.flush(solid=0.012)
    g = Geo("barrel_riv", cm, parent=B)
    if S < 12:
        for x in (4.26, 5.49, 5.61, 6.84, 6.96, 8.05):
            for a in range(-60, 236, 6):
                if S == 0 and rs.random() < 0.1:
                    continue
                p, n = on_barrel(x, a, RB + 0.01); g.rivet(p, n, 0.019)
        for k, (a, b_) in enumerate(((4.3, 5.5), (5.6, 6.85), (6.95, 8.05))):       # boyuna dikiş
            for q in (0, 5):
                d = 78 - k * 9 + q; p0, n = on_barrel(a, d, RB + 0.012); p1, _ = on_barrel(b_, d, RB + 0.012); g.rivets(p0, p1, 0.085, n, 0.017)
    else:           # kaplama kuşakları ve gergi vidaları
        for x in (4.24, 5.05, 5.86, 6.67, 7.48, 8.08):
            g.lathe((x - 0.028, 0, ZB), (1, 0, 0), [(0, RB + 0.015), (0.0, RB + 0.026), (0.056, RB + 0.026), (0.056, RB + 0.015)], 64, close=False)
            p, n = on_barrel(x, -28, RB + 0.03); g.box(p.x, p.y, p.z, 0.04, 0.05, 0.07)
        for (a, b_) in ((4.3, 5.0), (5.1, 5.8), (5.9, 6.6), (6.75, 7.4), (7.55, 8.0)):
            p0, n = on_barrel(a, 92, RB + 0.014); p1, _ = on_barrel(b_, 92, RB + 0.014); g.rivets(p0, p1, 0.12, n, 0.009)
    g.flush()
    if S >= 6:        # perçinli yamalar: 6-7'de çıplak çelik/astar, 12'den sonra siyah altında kabarık
        g = Geo("patches", T["steel_old"], parent=B, bevel=0.0)
        for k, (x, a, r) in enumerate(HOLES):
            m_ = T["black"] if S >= 12 else (T["primer"] if k % 2 == 0 else T["steel"])
            patch(g, x, a, r * 2 + 0.24, r * 2 + 0.2, RB + (0.026 if 5.55 < x < 6.9 else 0.014), m_, T["steel"] if S < 12 else m_)
        g.flush()
    # ocak (yanlarında gergi cıvataları)
    pf, L = prof_fbox()
    h2 = [(3.35, 0.72, 0.3)] if S < 8 else []
    g = Geo("firebox", fb, parent=B, sharp=45); shell(g, 2.15, 4.22, pf, L, h2 if S < 6 else [], [(2.7, 2.4, 0.5, 0.05)] if S < 12 else [], seed=9)
    g.flush(solid=0.012)
    g = Geo("firebox_ends", fb, parent=B, sharp=30)
    for x in (2.15, 4.22):
        pts = []
        for i in range(33):
            y, z, _, _ = pf(L * i / 32); pts.append((x, y * 0.995, z))
        g.poly(pts, (0.012, 0, 0))
    g.flush()
    g = Geo("stays", fb, parent=B)
    if S < 12:
        for i in range(12):
            for j in range(8):
                x, z = 2.3 + i * 0.165, 1.16 + j * 0.16
                if S < 8 and math.hypot(x - 3.35, z - 1.74) < 0.42:
                    continue
                y = pf(z - 1.02)[0]; g.rivet((x, y + 0.006, z), (0, 1, 0), 0.02, 0.012)
        for x in (2.2, 4.17):
            for s_ in np.arange(0.05, L, 0.085):
                y, z, ny, nz = pf(s_); g.rivet((x, y + ny * 0.008, z + nz * 0.008), (0, ny, nz), 0.017)
    else:
        for x in (2.2, 2.85, 3.5, 4.15):
            pts = [Vector((x, pf(L * i / 40)[0] + pf(L * i / 40)[2] * 0.02, pf(L * i / 40)[1] + pf(L * i / 40)[3] * 0.02)) for i in range(41)]
            for a, b_ in zip(pts[:-1], pts[1:]):
                g.beam(a, b_, 0.055, 0.02, up=(1, 0, 0))
    g.flush()
    # yıkama tapaları
    g = Geo("washout", T["brass"] if S >= 12 else fb, parent=B)
    for x in (2.55, 3.05, 3.55, 4.0):
        p = pf(1.62); g.cyl((x, p[0], p[1]), (x, p[0] + 0.05 * p[2], p[1] + 0.05 * p[3]), 0.045, n=10); g.box(x, p[0] + 0.075 * p[2], p[1] + 0.075 * p[3], 0.05, 0.05, 0.05, Matrix.Rotation(math.atan2(p[3], p[2]), 3, "X"))
    g.flush()
    # muayene kapağı: içi görünen ocak. <7 yıkık tuğla, 7 yeni örülmüş ateş tuğlası, >=8 kapaklı
    if S < 8:
        g = Geo("fb_hole", T["dark"], parent=B); g.box(3.35, 0.5, 1.72, 1.3, 0.03, 1.1); g.flush()
        g = Geo("fb_brick", T["brick_f"], parent=B, bevel=0.006, seg=1)
        for j in range(9):
            for i in range(6):
                if S < 7 and (j > 1 + int(2 * math.sin(i * 1.3 + 1) + 0.8) or S == 0):
                    continue
                g.box(2.83 + i * 0.215 + (0.107 if j % 2 else 0), 0.6 + rs.uniform(-0.006, 0.006), 1.24 + j * 0.105, 0.205, 0.1, 0.095)
        g.flush()
        if S == 7:
            lamp(3.35, camp.T1 + 0.75, 2.2, power=22)
        if S >= 6:        # kesilmiş temiz ağız çerçevesi
            g = Geo("fb_frame", T["primer"], parent=B, bevel=0.006)
            for (cx, cz, sx, sz) in ((3.35, 1.34, 0.96, 0.08), (3.35, 2.14, 0.96, 0.08), (2.87, 1.74, 0.08, 0.88), (3.83, 1.74, 0.08, 0.88)):
                g.box(cx, 0.815, cz, sx, 0.03, sz)
            for q in range(8):
                g.rivet((2.93 + q * 0.12, 0.832, 1.34), (0, 1, 0), 0.016); g.rivet((2.93 + q * 0.12, 0.832, 2.14), (0, 1, 0), 0.016)
            g.flush()
    elif S < 12:
        g = Geo("fb_cover", T["primer"], parent=B, bevel=0.008); g.box(3.35, 0.82, 1.74, 0.98, 0.022, 0.88)
        for q in range(9):
            for zz in (1.35, 2.13):
                g.rivet((2.9 + q * 0.112, 0.832, zz), (0, 1, 0), 0.018)
        for q in range(1, 7):
            for xx in (2.9, 3.8):
                g.rivet((xx, 0.832, 1.35 + q * 0.112), (0, 1, 0), 0.018)
        g.flush()
    # kül sandığı + (yanıyorsa) kor ışığı
    g = Geo("ashpan", finish(8, None, "soot"), parent=B, bevel=0.01); g.box(3.2, 0, 0.84, 1.9, 1.0, 0.34, taper=1.25)
    if S >= 16:
        g.use(T["fireglow"]).box(3.0, 0.515, 0.98, 0.9, 0.02, 0.05); g.box(4.12, 0.0, 0.9, 0.03, 0.7, 0.07)
    g.flush()
    if S >= 16:
        lamp(3.1, camp.T1 + 0.95, RZ + 0.62, (1.0, 0.36, 0.08), 34, 0.1)
    # buhar kubbesi
    dm = finish(12)
    g = Geo("dome", dm, parent=B, sharp=40)
    g.lathe((6.3, 0, ZB + RB - 0.1), (0, 0, 1), [(0, 0.47), (0.08, 0.41), (0.13, 0.36), (0.38, 0.355), (0.46, 0.33), (0.53, 0.25), (0.57, 0.12), (0.58, 0.001)], 40, close=False)
    if S >= 12:
        g.use(T["brass"]).lathe((6.3, 0, ZB + RB + 0.045), (0, 0, 1), [(0, 0.363), (0, 0.374), (0.035, 0.374), (0.035, 0.36)], 40, close=False)
    g.flush()
    # emniyet ventili flanşı -> 14: pirinç ventiller, düdük, vana kolektörü, manometre
    g = Geo("fittings", fb, parent=B, bevel=0.0)
    g.cyl((3.7, 0, ZB + 0.8), (3.7, 0, ZB + 0.92), 0.2, n=20)
    for k in range(10):
        a = k * 0.628; g.rivet((3.7 + math.cos(a) * 0.17, math.sin(a) * 0.17, ZB + 0.92), (0, 0, 1), 0.017)
    if S >= 14:
        br = T["brass"]; g.use(br)
        for y in (-0.09, 0.09):
            g.lathe((3.7, y, ZB + 0.92), (0, 0, 1), [(0, 0.075), (0.03, 0.075), (0.04, 0.05), (0.19, 0.05), (0.2, 0.068), (0.25, 0.068), (0.27, 0.03), (0.33, 0.02)], 16)
        g.beam((3.55, -0.0, ZB + 1.2), (3.9, 0.0, ZB + 1.2), 0.02, 0.025)
        g.lathe((3.1, 0.22, ZB + 0.8), (0, 0, 1), [(0, 0.03), (0.14, 0.03), (0.15, 0.055), (0.17, 0.055), (0.18, 0.03), (0.2, 0.058), (0.36, 0.058), (0.39, 0.02), (0.42, 0.012)], 14)      # düdük
        g.cyl((2.45, -0.35, ZB + 0.9), (2.45, 0.45, ZB + 0.9), 0.06, n=12)              # buhar kolektörü
        for y in (-0.25, 0.0, 0.25, 0.42):
            g.cyl((2.45, y, ZB + 0.9), (2.62, y, ZB + 0.92), 0.022, n=8); g.use(T["red"]).lathe((2.62, y, ZB + 0.92), (1, 0, 0), [(0, 0.055), (0.015, 0.055)], 12); g.use(br)
        g.use(T["copper"])
        for (y, zz) in ((0.42, 0.0), (0.25, 0.03)):
            p1, _ = on_barrel(4.4, 40 + zz * 200, RB + 0.05); p2, _ = on_barrel(7.7, 34 + zz * 200, RB + 0.05)
            g.tube([(2.66, y, ZB + 0.92), (3.0, y + 0.2, ZB + 0.82), (3.6, p1.y + 0.02, p1.z + 0.05), p1, p2, (7.95, 0.85, 2.2), (8.1, 1.0, 1.75)], 0.014, 7)
        g.use(br).lathe((2.32, 0.62, ZB + 0.72), (0.3, 1, 0.35), [(0, 0.1), (0.05, 0.1), (0.055, 0.085)], 20); g.use(T["glass_g"]).lathe((2.332, 0.665, ZB + 0.737), (0.3, 1, 0.35), [(0.006, 0.084), (0.008, 0.001)], 20, close=False)
    g.flush()
    # kum sandığı (12) ve kum boruları, yağlayıcı
    if S >= 12:
        g = Geo("sandbox", T["black"], parent=B, bevel=0.07, seg=4)
        g.box(5.1, 0, ZB + RB + 0.12, 0.72, 0.9, 0.46, taper=0.86); g.flush()
        g = Geo("sand_det", T["black"], parent=B, bevel=0.0)
        g.cyl((5.1, 0, ZB + RB + 0.33), (5.1, 0, ZB + RB + 0.39), 0.17, n=20); g.beam((5.0, 0, ZB + RB + 0.41), (5.2, 0, ZB + RB + 0.41), 0.025, 0.025)
        for (x0, x1) in ((4.85, 4.12), (5.1, 5.62), (5.33, 7.12)):
            for s in (1, -1):
                g.tube([(x0, s * 0.43, ZB + 0.72), (x0, s * 0.72, ZB + 0.5), (x0 * 0.9 + x1 * 0.1, s * 0.86, ZB - 0.1), (x1, s * 0.9, 1.7), (x1, s * 0.78, 0.95), (x1 - 0.05, s * 0.76, 0.3)], 0.021, 7)
        g.use(T["brass"]).box(7.05, 1.12, 1.86, 0.34, 0.2, 0.22); g.use(T["steel"]).cyl((7.05, 1.12, 1.97), (7.05, 1.12, 2.03), 0.04, n=10); g.cyl((7.22, 1.12, 1.86), (7.3, 1.12, 1.86), 0.06, n=12)
        g.use(T["copper"])
        for k in range(5):
            g.tube([(6.92 + k * 0.06, 1.2, 1.8), (6.94 + k * 0.05, 1.26, 1.7), (7.3 + k * 0.05, 1.28, 1.55 - k * 0.03), (7.7 + k * 0.1, 1.2, 1.5 - k * 0.06)], 0.007, 5)
        g.flush()


def smokebox(B):
    S = STEP; rs = random.Random(6)
    m_ = finish(8, None, "soot")
    g = Geo("smokebox", m_, parent=B, sharp=50)
    f, pl = prof_circ(RB + 0.045)
    shell(g, 8.1, 9.42, f, pl, [(8.95, ang_s(20), 0.16), (8.4, ang_s(-12), 0.09)] if S < 6 else [], [(8.8, ang_s(60), 0.5, 0.08)] if S < 8 else [], seed=31)
    g.flush(solid=0.014)
    g = Geo("smokebox_riv", m_, parent=B)
    R = RB + 0.05
    for x in (8.14, 8.22, 9.3, 9.38):
        for a in range(-60, 240, 6):
            p, n = on_barrel(x, a, R); g.rivet(p, n, 0.02)
    g.lathe((9.34, 0, ZB), (1, 0, 0), [(0, R), (0, R + 0.03), (0.09, R + 0.03), (0.1, R - 0.02), (0.1, 0.72)], 56, close=False)
    for a in range(0, 360, 10):
        g.rivet((9.44, math.cos(math.radians(a)) * (R - 0.05), ZB + math.sin(math.radians(a)) * (R - 0.05)), (1, 0, 0), 0.018)
    if S in (6, 7):
        patch(g, 8.95, 20, 0.6, 0.5, R, T["steel"], T["steel"])
    g.flush()
    # iç: boru aynası
    open_ = S == 5 or S == 4
    g = Geo("tubeplate", T["scraped"] if S < 5 else T["soot"], parent=B); g.cyl((8.95, 0, ZB), (8.99, 0, ZB), 0.8, n=40)
    n = 0
    for iy in range(-5, 6):
        for iz in range(-5, 6):
            y, z = iy * 0.125 + (0.062 if iz % 2 else 0), iz * 0.11
            if math.hypot(y, z) < 0.62:
                if S >= 5:
                    # 5. adım: yeni borular önden sürülüyor, demet duman kutusundan dışarı taşar
                    ln = 0.05 if not (S == 5 and rs.random() < 0.72) else rs.uniform(1.15, 2.3)
                    g.use(T["copper"] if rs.random() < 0.25 else T["steel"]).lathe((8.99, y, ZB + z), (1, 0, 0), [(0, 0.042), (ln, 0.042), (ln, 0.03), (0.0, 0.03)], 12, close=False)
                else:
                    g.use(T["dark"] if rs.random() < 0.7 else T["rust"]).lathe((8.99, y, ZB + z), (1, 0, 0), [(0, 0.045), (0.012, 0.045), (0.013, 0.001)], 10, close=False)
    g.flush()
    if S == 5:       # demeti taşıyan ahşap çatkı (ön sahanlıkta) ve bağ ipi
        g = Geo("tube_rest", camp.MAT["wood_new"], parent=B, bevel=0.006)
        for sy in (-0.72, 0.72):
            g.beam((9.98, sy, 1.12), (9.98, sy, ZB - 0.56), 0.1, 0.1); g.beam((9.98, sy, 1.5), (9.6, sy, 1.14), 0.07, 0.07)
        g.beam((9.98, -0.86, ZB - 0.7), (9.98, 0.86, ZB - 0.7), 0.12, 0.13)
        g.flush()
    # kapı
    dm = finish(8, None, "soot")
    if S == 0:       # kapı yamulmuş, yarı düşmüş
        d = anchor("sb_door", 9.46, 0.74, ZB - 0.05, rz=0.55, rx=0.25, parent=B)
    elif S < 8:
        d = anchor("sb_door", 9.46, 0.76, ZB, rz=2.75 if S == 5 else (1.95 if S == 4 else 0.9), parent=B)
    else:
        d = anchor("sb_door", 9.46, 0.76, ZB, rz=0.0, parent=B)
    # kapı yerel: menteşe y=0, kapak ortası y=-0.76; dış yüz +x
    g = Geo("sb_door_m", dm, parent=d, sharp=40)
    g.lathe((0, -0.76, 0), (1, 0, 0), [(-0.02, 0.73), (0.02, 0.735), (0.035, 0.70), (0.07, 0.55), (0.1, 0.35), (0.112, 0.12), (0.114, 0.001)], 48, close=False)
    g.lathe((0, -0.76, 0), (1, 0, 0), [(-0.021, 0.73), (-0.02, 0.001)], 48, close=False)
    g.flush()
    g = Geo("sb_door_d", dm, parent=d, bevel=0.006)
    for z in (-0.26, 0.26):
        pts = [Vector((0.03 + 0.085 * (1 - ((-0.76 - y) / 0.72) ** 2) if abs(-0.76 - y) < 0.72 else 0.03, y, z)) for y in np.linspace(0.02, -1.15, 9)]
        for a, b_ in zip(pts[:-1], pts[1:]):
            g.beam(a, b_, 0.075, 0.022, up=(1, 0, 0))
        g.cyl((0.02, 0.03, z - 0.09), (0.02, 0.03, z + 0.09), 0.028, n=10)
    for a in range(0, 360, 30):
        y, z = -0.76 + math.cos(math.radians(a)) * 0.74, math.sin(math.radians(a)) * 0.74
        if S >= 8:
            g.box(0.03, y, z, 0.05, 0.05, 0.09, Matrix.Rotation(-math.radians(a) + PI / 2, 3, "X"))
    g.use(T["steel"] if S >= 8 else dm)
    g.lathe((0.12, -0.76, 0), (1, 0, 0), [(0, 0.04), (0.13, 0.04)], 12)
    if S > 0:
        n = 24
        g.tube([(0.24, -0.76 + math.cos(2 * PI * k / n) * 0.19, math.sin(2 * PI * k / n) * 0.19) for k in range(n + 1)], 0.014, 8)
        for k in range(4):
            a = k * PI / 2 + 0.4; g.cyl((0.23, -0.76, 0), (0.24, -0.76 + math.cos(a) * 0.19, math.sin(a) * 0.19), 0.011, n=6)
    g.cyl((0.2, -0.76, 0), (0.22, -0.55, -0.12), 0.014, n=6)
    g.flush()
    if S >= 8:           # numara plakası
        g = Geo("sb_plate", T["red"], parent=B, bevel=0.006); g.box(9.565, 0, ZB - 0.42, 0.02, 0.62, 0.17); g.flush()
        text("45171", (9.578, 0, ZB - 0.42), (0, -1, 0), (0, 0, 1), 0.15, camp.MAT["paint_w"], "Oswald-Bold.ttf", 0.0, 1, parent=B)
    # baca
    zc = ZB + RB
    if S < 8:
        g = Geo("chim_stump", m_, parent=B, sharp=40)
        n = 26; vs = []; rs2 = random.Random(2)
        for k in range(n):
            a = 2 * PI * k / n; h = 0.2 + 0.1 * math.sin(2 * a + 1) + rs2.uniform(-0.05, 0.05)
            for (r, z) in ((0.31, 0.0), (0.24, 0.07), (0.215, h)):
                vs.append((8.75 + math.cos(a) * r, math.sin(a) * r, zc + z))
        g.add(vs, [f_ for k in range(n) for f_ in ((k * 3, ((k + 1) % n) * 3, ((k + 1) % n) * 3 + 1, k * 3 + 1), (k * 3 + 1, ((k + 1) % n) * 3 + 1, ((k + 1) % n) * 3 + 2, k * 3 + 2))])
        g.flush(solid=0.02)
        g = Geo("chim_dark", T["dark"], parent=B); g.cyl((8.75, 0, zc), (8.75, 0, zc + 0.08), 0.2, n=20); g.flush()
    else:
        cm = T["black"] if S >= 12 else T["soot"]
        g = Geo("chimney", cm, parent=B, sharp=40)
        g.lathe((8.75, 0, zc - 0.03), (0, 0, 1), [(0, 0.36), (0.05, 0.3), (0.11, 0.245), (0.2, 0.225), (0.5, 0.215), (0.52, 0.245), (0.56, 0.262), (0.6, 0.262), (0.63, 0.235), (0.63, 0.19), (0.2, 0.18)], 40, close=False)
        for k in range(14):
            a = 2 * PI * k / 14; g.rivet((8.75 + math.cos(a) * 0.31, math.sin(a) * 0.31, zc + 0.035), (0, 0, 1), 0.016)
        g.use(T["dark"]).cyl((8.75, 0, zc + 0.2), (8.75, 0, zc + 0.25), 0.19, n=20)
        g.flush()


def frame_running(B):
    S = STEP; rs = random.Random(12)
    fm = finish(4, 8, "black", "primer")       # kaynaktan sonra antipas sürülür
    g = Geo("frame", fm, parent=B, bevel=0.01)
    # ana şasi levhaları: dingil çatalları ve hafifletme delikli profil
    pts = [(-0.15, 1.42), (-0.15, 0.78), (0.9, 0.66), (1.62, 0.66), (1.62, 1.0), (2.18, 1.0), (2.18, 0.66), (3.12, 0.66), (3.12, 1.0), (3.68, 1.0), (3.68, 0.66), (4.62, 0.66), (4.62, 1.0), (5.18, 1.0), (5.18, 0.66),
           (6.12, 0.66), (6.12, 1.0), (6.68, 1.0), (6.68, 0.72), (8.9, 0.86), (9.95, 0.86), (9.95, 1.36), (8.9, 1.5), (7.4, 1.5), (4.0, 1.38), (2.0, 1.38)]
    for s in (-1, 1):
        for (a, b_) in (((-0.15, 0.78), (1.62, 1.42)), ((2.18, 0.66), (3.12, 1.4)), ((3.68, 0.66), (4.62, 1.4)), ((5.18, 0.66), (6.12, 1.42)), ((6.68, 0.72), (9.95, 1.46))):
            g.box((a[0] + b_[0]) / 2, s * 0.56, (a[1] + b_[1]) / 2, b_[0] - a[0], 0.045, b_[1] - a[1])
        for x in AX:
            g.box(x, s * 0.56, 1.22, 0.62, 0.045, 0.4)
        g.rivets((0.1, s * 0.585, 1.34), (9.8, s * 0.585, 1.4), 0.2, (0, s, 0), 0.02)
    for x in (0.2, 2.65, 4.15, 5.65, 7.2, 9.0):
        g.box(x, 0, 1.05, 0.05, 1.1, 0.55)
    g.flush()
    # yaylar
    g = Geo("springs", finish(4, None, "black"), parent=B)
    for x in AX + [XP]:
        for s in (-1, 1):
            stock.leaf_spring(g, x, s * 0.68, (RD if x != XP else RP + 0.1) + 0.42, 0.85, 8, 0.1)
    g.flush()
    if S >= 4:      # kaynak dikişleri: 4-5'te parlak, sonra boya altında
        g = Geo("weld", T["weld"] if S < 8 else T["black"], parent=B)
        for (a, b_) in (((2.62, 0.7), (2.75, 1.36)), ((5.62, 0.7), (5.5, 1.38)), ((7.1, 0.76), (7.25, 1.46)), ((4.2, 0.7), (4.06, 1.36)), ((9.05, 0.9), (9.2, 1.45))):
            pts = [(a[0] + (b_[0] - a[0]) * k / 16 + rs.uniform(-0.012, 0.012), 0.59, a[1] + (b_[1] - a[1]) * k / 16) for k in range(17)]
            g.tube(pts, [0.02 + 0.006 * (k % 2) for k in range(17)], 7)
        g.flush()
        if S < 8:
            g = Geo("gussets", T["steel_old"], parent=B, bevel=0.006)
            for (x, z) in ((2.68, 1.05), (5.56, 1.05), (7.18, 1.12)):
                g.box(x, 0.592, z, 0.34, 0.016, 0.42, Matrix.Rotation(0.08, 3, "Y"))
            g.flush()
    # yürüme yolu (sahanlık)
    wm = finish(6, 12, "black", "scraped"); zr = 1.72
    for s in (-1, 1):
        g = Geo("running", wm, parent=B, bevel=0.006, seg=1)
        for k in range(8):
            a, b_ = 2.25 + k * 0.8, 2.25 + (k + 1) * 0.8
            if b_ > 8.65:
                break
            if S < 6 and s > 0 and k in (2, 5):
                continue
            tl = 0.0 if S >= 6 or s < 0 else rs.uniform(-0.07, 0.05)
            g.box((a + b_) / 2, s * 1.07, zr + tl * 0.4, b_ - a - 0.01, 0.5, 0.014, Matrix.Rotation(tl, 3, "X"))
            for q in range(5):       # baklava saç dişleri
                for w in range(3):
                    g.box(a + 0.09 + q * 0.155, s * (0.93 + w * 0.14), zr + 0.009 + tl * 0.4, 0.07, 0.014, 0.006, (0.6 if (q + w) % 2 else -0.6))
        g.beam((2.2, s * 1.32, zr - 0.045), (8.65, s * 1.32, zr - 0.045), 0.02, 0.09)
        for x in (2.5, 3.9, 5.3, 6.6):
            g.poly([(x, s * 0.6, zr - 0.02), (x, s * 1.28, zr - 0.02), (x, s * 1.28, zr - 0.08), (x, s * 0.6, zr - 0.42)], (0.018, 0, 0))
        g.flush()
    # tutunma kolu
    if S >= 12 or S == 0:
        g = Geo("handrail", T["steel"] if S >= 12 else T["crust"], parent=B)
        for s in ((-1, 1) if S >= 12 else (1,)):
            pts = [(x, s * (RB + 0.13) * math.cos(0.38), ZB + (RB + 0.13) * math.sin(0.38) - (0.0 if S else 0.35 * max(0, math.sin((x - 4.5) * 1.1)))) for x in np.linspace(2.4, 9.3 if S >= 12 else 7.0, 24)]
            g.tube(pts, 0.017, 8)
            if S >= 12:
                g.tube([(9.3, s * (RB + 0.13) * math.cos(0.38), ZB + 0.34), (9.62, s * 0.7, ZB + 0.36), (9.64, 0, ZB + 0.6)], 0.015, 8)
            for x in np.arange(2.7, 9.3 if S >= 12 else 5.0, 0.95):
                g.cyl((x, s * RB * math.cos(0.38), ZB + RB * math.sin(0.38)), (x, s * (RB + 0.14) * math.cos(0.38), ZB + (RB + 0.14) * math.sin(0.38)), 0.02, 0.014, 8); g.ball((x, s * (RB + 0.13) * math.cos(0.38), ZB + (RB + 0.13) * math.sin(0.38)), 0.028, 8, 6)
        g.flush()
    # ön sahanlık, tampon kirişi, tamponlar, kanca
    bm = T["red"] if S >= 11 else finish(4, 11, "red", "scraped")
    g = Geo("front_deck", wm, parent=B, bevel=0.008)
    g.box(9.35, 0, 1.44, 1.25, 1.5, 0.02)
    g.poly([(8.72, 0.7, 1.72), (8.72, 1.3, 1.72), (9.4, 1.3, 1.45), (9.4, 0.7, 1.45)], (0, 0, 0.016)); g.poly([(8.72, -1.3, 1.72), (8.72, -0.7, 1.72), (9.4, -0.7, 1.45), (9.4, -1.3, 1.45)], (0, 0, 0.016))
    g.box(9.68, 0, 1.44, 0.6, 2.6, 0.018)
    g.beam((9.3, 0.45, 1.46), (9.42, 0.42, ZB - 0.55), 0.06, 0.05); g.beam((9.3, -0.45, 1.46), (9.42, -0.42, ZB - 0.55), 0.06, 0.05)
    g.flush()
    g = Geo("beam", bm, parent=B, bevel=0.012)
    g.box(9.97, 0, 1.12, 0.07, 2.7, 0.56)
    for y in np.arange(-1.25, 1.3, 0.125):
        for z in (0.9, 1.35):
            g.rivet((10.005, y, z), (1, 0, 0), 0.018)
    if S >= 11:
        g.use(T["white"])
        for (cy, cz, sy, sz) in ((0, 1.385, 2.68, 0.025), (0, 0.855, 2.68, 0.025), (1.33, 1.12, 0.025, 0.54), (-1.33, 1.12, 0.025, 0.54)):
            g.box(10.006, cy, cz, 0.006, sy, sz)
    g.flush()
    g = Geo("bufs", bm, parent=B)
    if S == 0:
        g.T = Matrix.Translation((0, 0, 0.0)) @ Matrix.Rotation(0.05, 4, "Z")
    stock.buffers(g, 10.0, 1.08, 1, T["steel_old"] if S >= 4 else T["crust"], bm, 0.88, 0.21); g.T = None
    stock.coupling(g, 10.0, 1.08, 1, finish(4, None))
    if S >= 11:
        for s in (-1, 1):       # fren hortumları
            g.use(T["cable"]).tube([(9.99, s * 0.42, 1.0), (10.14, s * 0.42, 0.98), (10.2, s * 0.42, 0.8), (10.16, s * 0.42, 0.58)], 0.032, 8); g.use(T["red"]).box(10.12, s * 0.42, 1.02, 0.1, 0.05, 0.05)
    g.flush()
    # merdivenler
    g = Geo("steps", wm, parent=B, bevel=0.005, seg=1)
    for (x, y) in ((9.6, 1.22), (0.35, 1.3)):
        for sx in (-0.2, 0.2):
            g.beam((x + sx, y, 1.44), (x + sx, y, 0.42), 0.012, 0.05)
        for z in (0.45, 0.78, 1.1):
            g.box(x, y + 0.03, z, 0.42, 0.2, 0.02)
    g.flush()


def cylinders(B):
    S = STEP
    cm = finish(9, 12, "black", "gprimer")
    for s in (-1, 1):
        g = Geo("cyl", cm, parent=B, sharp=40)
        y = s * 1.05
        g.lathe((7.62, y, 0.95), (1, 0, 0), [(0, 0.27), (0, 0.33), (0.04, 0.35), (0.1, 0.35), (0.11, 0.335), (1.03, 0.335), (1.04, 0.35), (1.1, 0.35), (1.14, 0.33)], 36, close=False)
        g.lathe((7.55, s * 1.0, 1.44), (1, 0, 0), [(0, 0.12), (0, 0.19), (0.06, 0.2), (1.2, 0.2), (1.26, 0.19), (1.26, 0.12), (1.3, 0.1), (1.3, 0.001)], 28)
        g.box(8.18, s * 0.84, 1.22, 0.95, 0.42, 0.55)
        if S >= 12:
            for x in (7.95, 8.38):
                g.lathe((x, y, 0.95), (1, 0, 0), [(0, 0.337), (0, 0.345), (0.04, 0.345), (0.04, 0.337)], 36, close=False)
        g.flush()
        g = Geo("cyl_cov", T["steel"] if S >= 9 else cm, parent=B)
        if S >= 9 or s < 0:
            g.lathe((8.76, y, 0.95), (1, 0, 0), [(0, 0.33), (0.03, 0.325), (0.05, 0.24), (0.08, 0.2), (0.085, 0.001)], 32, close=False)
            for k in range(14):
                a = 2 * PI * k / 14; g.cyl((8.78, y + math.cos(a) * 0.28, 0.95 + math.sin(a) * 0.28), (8.81, y + math.cos(a) * 0.28, 0.95 + math.sin(a) * 0.28), 0.019, n=6)
        else:        # kapaksız: içi görünen silindir
            g.use(T["dark"]).lathe((8.5, y, 0.95), (1, 0, 0), [(0, 0.001), (0.001, 0.25), (0.27, 0.25)], 28, close=False); g.use(cm).lathe((8.76, y, 0.95), (1, 0, 0), [(0, 0.33), (0, 0.25)], 32, close=False)
            for k in range(14):
                a = 2 * PI * k / 14; g.cyl((8.76, y + math.cos(a) * 0.29, 0.95 + math.sin(a) * 0.29), (8.81, y + math.cos(a) * 0.29, 0.95 + math.sin(a) * 0.29), 0.012, n=6)
        g.use(T["steel"] if S >= 9 else cm)
        g.lathe((7.62, y, 0.95), (-1, 0, 0), [(0, 0.3), (0.05, 0.27), (0.06, 0.1), (0.14, 0.09)], 24)
        # kılavuz kızaklar
        for dz in (0.17, -0.17):
            g.box(7.05, y, 0.95 + dz, 1.1, 0.09, 0.05)
        g.use(cm).box(6.52, y, 0.98, 0.05, 0.2, 0.62); g.beam((6.5, s * 0.6, 1.25), (6.5, s * 1.2, 1.25), 0.05, 0.12)
        if S >= 9:
            g.use(T["brass"])
            for x in (7.75, 8.65):
                g.cyl((x, y, 0.62), (x, y, 0.52), 0.02, n=8); g.tube([(x, y, 0.53), (x + 0.12, y + s * 0.03, 0.45)], 0.012, 6)
        g.flush()


def rods(B):
    S = STEP
    if S < 10:
        return
    st = T["steel"]
    for s in (-1, 1):
        ca = CA + (0 if s > 0 else PI / 2)
        px = lambda x: Vector((x + math.cos(ca) * CR, 0, RD + math.sin(ca) * CR))
        g = Geo("rods", st, parent=B, bevel=0.006, seg=1)
        y1, y2 = s * 0.93, s * 1.04
        for a, b_ in zip(AX[:-1], AX[1:]):       # bağlama kolları (I kesit: gövde + ince ara)
            p, q = px(a), px(b_); p.y = q.y = y1
            g.beam(p, q, 0.03, 0.055); g.beam(p + Vector((0, 0, 0.038)), q + Vector((0, 0, 0.038)), 0.055, 0.022); g.beam(p - Vector((0, 0, 0.038)), q - Vector((0, 0, 0.038)), 0.055, 0.022)
        for x in AX:
            p = px(x); p.y = y1; o = Vector((0, 0.045, 0))
            g.cyl(p - o, p + o, 0.105, n=22); g.use(T["brass"]).cyl(p + o * s * 0.9, p + o * s * 1.25, 0.07, n=18); g.use(st).cyl(p + o * s * 1.2, p + o * s * 1.6, 0.045, n=6)
            g.cyl(p + Vector((0, 0, 0.1)), p + Vector((0, 0, 0.15)), 0.025, n=8)
        # ana biyel
        w = px(AX[1]); w.y = y2 + s * 0.02; xh = Vector((7.02, s * 1.05, 0.95))
        d = (xh - w).normalized()
        g.beam(w, xh, 0.035, 0.07); g.beam(w + Vector((0, 0, 0.05)), xh + Vector((0, 0, 0.04)), 0.06, 0.025); g.beam(w - Vector((0, 0, 0.05)), xh - Vector((0, 0, 0.04)), 0.06, 0.025)
        for (p, r) in ((w, 0.14), (xh, 0.085)):
            g.cyl(p - Vector((0, 0.05, 0)), p + Vector((0, 0.05, 0)), r, n=22); g.use(T["brass"]).cyl(p + Vector((0, s * 0.048, 0)), p + Vector((0, s * 0.06, 0)), r * 0.68, n=18); g.use(st)
        # çapraz kafa, piston mili
        g.box(7.02, s * 1.05, 0.95, 0.3, 0.13, 0.28); g.cyl((7.1, s * 1.05, 0.95), (7.6, s * 1.05, 0.95), 0.038, n=14)
        # Walschaerts: eksantrik krank, çubuk, kulis, avans kolu, valf mili
        ec = w + Vector((math.cos(ca + 2.1) * 0.24, s * 0.09, math.sin(ca + 2.1) * 0.24)); wo = w + Vector((0, s * 0.09, 0))
        g.beam(wo, ec, 0.03, 0.07); g.cyl(ec - Vector((0, 0.03, 0)), ec + Vector((0, 0.03, 0)), 0.05, n=14)
        lk = Vector((5.75, s * 1.13, 1.02))
        g.beam(ec, lk, 0.03, 0.045)
        pts = [Vector((5.75 + 0.1 * (1 - (k / 4 - 1) ** 2), s * 1.13, 1.0 + k * 0.07)) for k in range(9)]
        for a, b_ in zip(pts[:-1], pts[1:]):
            g.beam(a, b_, 0.05, 0.075, up=(1, 0, 0))
        g.beam((5.83, s * 1.1, 1.4), (7.12, s * 1.06, 1.5), 0.03, 0.045); g.cyl((7.1, s * 1.0, 1.44), (7.55, s * 1.0, 1.44), 0.024, n=10)
        g.beam((7.14, s * 1.13, 1.55), (7.08, s * 1.13, 0.72), 0.03, 0.045, up=(1, 0, 0)); g.beam((7.08, s * 1.13, 0.74), (7.02, s * 1.12, 0.84), 0.03, 0.04)
        g.use(T["black"]).box(5.8, s * 0.95, 1.6, 0.4, 0.4, 0.12); g.beam((5.8, s * 1.0, 1.6), (5.8, s * 1.0, 1.2), 0.05, 0.16)
        g.flush()


def wheels(W):
    """Bağlı dingiller + ön dingil (raya göre konumlu ana çapa altında)."""
    S = STEP
    if S < 3:
        return
    body = T["red"] if S >= 10 else T["scraped"]
    tyre = T["steel"] if S >= 4 else T["steel_old"]
    g = Geo("drivers", tyre, parent=W, sharp=40)
    for i, x in enumerate(AX):
        for s in (-1, 1):
            ca = CA + (0 if s > 0 else PI / 2)
            stock.spoked_wheel(g, (x, s * 0.75, RD), RD, 14, s, 0.135, (tyre, body), crank=(CR, ca), cw=1.5 if i == 1 else 1.1, ang=ca)
        g.use(T["steel_old"]).cyl((x, -0.95, RD), (x, 0.95, RD), 0.085, n=16)
        for s in (-1, 1):
            g.use(T["steel"]).cyl((x, s * 0.82, RD), (x, s * 0.845, RD), 0.06, n=14)
    for s in (-1, 1):
        stock.spoked_wheel(g, (XP, s * 0.75, RP), RP, 10, s, 0.13, (tyre, body), hub=0.09)
    g.use(T["steel_old"]).cyl((XP, -0.92, RP), (XP, 0.92, RP), 0.065, n=14)
    g.flush()


def brakes(B):
    if STEP < 11:
        return
    g = Geo("brakes", T["black"], parent=B, bevel=0.006, seg=1)
    for x in AX:
        for s in (-1, 1):
            a0 = PI - 0.35
            pts = [(x + math.cos(a0 + k * 0.1) * (RD + 0.045), s * 0.75, RD + math.sin(a0 + k * 0.1) * (RD + 0.045)) for k in range(8)]
            g.use(T["steel_old"])
            for a, b_ in zip(pts[:-1], pts[1:]):
                g.beam(a, b_, 0.1, 0.07, up=(0, 1, 0))
            g.use(T["black"]).beam((x - RD - 0.1, s * 0.83, 1.3), (x - RD - 0.09, s * 0.83, 0.42), 0.03, 0.06, up=(1, 0, 0))
        g.cyl((x - RD - 0.09, -0.85, 0.44), (x - RD - 0.09, 0.85, 0.44), 0.028, n=8)
    g.beam((1.0, 0.0, 0.42), (6.2, 0.0, 0.42), 0.05, 0.03)
    g.flush()
    # çift kademeli hava pompası (kamera tarafı), hava depoları, borular
    g = Geo("airpump", T["black"], parent=B, sharp=40)
    for (dx, r) in ((-0.13, 0.13), (0.15, 0.12)):
        g.lathe((8.0 + dx, 1.13, 1.78), (0, 0, 1), [(0, r * 0.7), (0.02, r), (0.05, r), (0.06, r * 0.88)] + [(0.07 + k * 0.035 + e, r * (1.05 if e else 0.88)) for k in range(7) for e in (0.0, 0.012)] + [(0.33, r * 0.88), (0.34, r), (0.38, r), (0.39, r * 0.5), (0.46, r * 0.5), (0.47, r), (0.5, r), (0.51, r * 0.92), (0.78, r * 0.92), (0.79, r), (0.83, r), (0.86, r * 0.6)], 22)
    g.box(8.01, 0.98, 2.15, 0.45, 0.1, 0.5)
    for k in range(8):
        g.cyl((7.8 + k * 0.06, 1.23, 2.61), (7.8 + k * 0.06, 1.23, 2.64), 0.012, n=6)
    g.use(T["copper"]).tube([(8.15, 1.13, 2.63), (8.15, 1.1, 2.78), (7.7, 0.93, 2.85), (5.4, 0.92, 2.72), (4.4, 0.92, 2.7), (3.6, 0.86, 2.8)], 0.02, 8)
    g.use(T["black"]).tube([(7.9, 1.2, 1.8), (7.86, 1.34, 1.66), (6.6, 1.34, 1.62), (2.3, 1.36, 1.62), (1.6, 1.3, 1.1)], 0.018, 8)
    for s in (-1, 1):
        g.lathe((0.75, s * 1.12, 1.18), (1, 0, 0), [(0, 0.001), (0.02, 0.14), (0.06, 0.19), (1.0, 0.19), (1.04, 0.14), (1.06, 0.001)], 24, close=False)
        for x in (0.95, 1.6):
            g.lathe((x, s * 1.12, 1.18), (1, 0, 0), [(0, 0.192), (0, 0.202), (0.04, 0.202), (0.04, 0.192)], 24, close=False)
    g.flush()


def cab(B):
    S = STEP; rs = random.Random(21)
    zf, zt, w = 1.55, 3.3, 1.38
    new = S >= 13
    m_ = T["crust"] if S == 0 else (T["scraped"] if S < 13 else (T["primer"] if S == 13 else T["black"]))
    g = Geo("cab_frame", m_ if new else finish(13), parent=B, bevel=0.008)
    g.box(1.1, 0, zf, 2.3, 2 * w, 0.05)           # döşeme
    for s in (-1, 1):
        g.beam((0.0, s * w, zf - 0.02), (2.25, s * w, zf - 0.02), 0.05, 0.12)
        for (x, h) in ((0.05, zt), (0.75, 2.55), (2.2, zt)):
            lean = 0.12 if S == 0 and s > 0 else 0.0
            g.beam((x, s * w, zf), (x + lean, s * (w - lean * 0.4), h), 0.05, 0.05, up=(1, 0, 0))
        g.beam((0.05, s * w, zt), (2.2, s * w, zt), 0.05, 0.05)
    n = 12
    arch = lambda x, k, lift=0.0: Vector((x, -(w + 0.05) * math.cos(PI * k / n) if False else (w + 0.06) * (1 - 2 * k / n), zt + 0.36 * (1 - (1 - 2 * k / n) ** 2) + lift))
    for x in (0.05, 0.75, 1.45, 2.2):
        if S == 0 and x == 0.75:
            continue
        for k in range(n):
            g.beam(arch(x, k), arch(x, k + 1), 0.04, 0.045)
    g.flush()
    # sac kaplama
    def side_sheet(s, mat, holes=()):
        g = Geo("cab_side", mat, parent=B, sharp=40)
        y = s * (w + 0.03)
        # pencere boşluğu X 0.72-1.62, z 2.5-3.08
        for (x0, x1, z0, z1) in ((0.0, 2.27, 1.42, 2.5), (0.0, 0.72, 2.5, 3.08), (1.62, 2.27, 2.5, 3.08), (0.0, 2.27, 3.08, zt + 0.02)):
            nu, nv = max(2, int((x1 - x0) / 0.05)), max(2, int((z1 - z0) / 0.05)); vs, dead = [], []
            for j in range(nv + 1):
                for i in range(nu + 1):
                    x, z = x0 + (x1 - x0) * i / nu, z0 + (z1 - z0) * j / nv
                    off, rm = 0.0, False
                    for (hx, hz, hr) in holes:
                        d = math.hypot(x - hx, z - hz); a = math.atan2(z - hz, x - hx); r = hr * (1 + 0.25 * math.sin(3 * a + hx) + 0.18 * math.sin(7 * a + hz))
                        rm = rm or d < r; off -= max(0.0, 1 - max(0, d - r) / 0.15) ** 2 * 0.06
                    vs.append((x, y + s * off, z)); dead.append(rm)
            fs = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)
                  if not (dead[j * (nu + 1) + i] and dead[(j + 1) * (nu + 1) + i + 1])]
            g.add(vs, fs)
        g.flush(solid=0.012)
        g = Geo("cab_riv", mat, parent=B)
        yy = y + s * 0.008
        for (a, b_) in (((0.06, 1.46), (2.2, 1.46)), ((0.06, zt - 0.03), (2.2, zt - 0.03)), ((0.05, 1.5), (0.05, zt - 0.05)), ((2.21, 1.5), (2.21, zt - 0.05)), ((0.66, 2.44), (1.68, 2.44)), ((1.13, 1.5), (1.13, 2.4))):
            g.rivets((a[0], yy, a[1]), (b_[0], yy, b_[1]), 0.095, (0, s, 0), 0.014)
        for (cx, cz, sx, sz) in ((1.17, 2.5, 0.98, 0.045), (1.17, 3.08, 0.98, 0.045), (0.72, 2.79, 0.045, 0.6), (1.62, 2.79, 0.045, 0.6)):
            g.box(cx, y + s * 0.012, cz, sx, 0.03, sz)
        g.flush()

    if S == 0:
        side_sheet(1, T["crust"], [(1.75, 1.95, 0.32), (0.5, 2.2, 0.22), (0.2, 3.1, 0.3), (1.5, 1.5, 0.2)])
        side_sheet(-1, T["crust"], [(1.0, 2.0, 0.4)])
        g = Geo("cab_roof", T["crust"], parent=B, sharp=50)      # çatı sacı bükülüp öne sarkmış
        g.grid(lambda u, v: Vector((0.1 + 1.25 * u, 1.45 - 2.1 * v, 3.42 + 0.32 * (1 - (1 - 1.7 * v) ** 2) - 0.75 * max(0, 0.35 - v) / 0.35 * (0.5 + 0.5 * u) - 0.05 * math.sin(u * 7) * math.sin(v * 5))), 26, 26)
        g.flush(solid=0.012)
    elif new:
        side_sheet(1, m_); side_sheet(-1, m_)
        g = Geo("cab_roof", m_ if S == 13 else T["soot"], parent=B, sharp=50)
        Lx0, Lx1 = -0.28, 2.42
        rf = lambda u, v, lift=0.0: Vector((Lx0 + (Lx1 - Lx0) * u, (w + 0.14) * (1 - 2 * v), zt + 0.02 + 0.40 * (1 - (1 - 2 * v) ** 2) + lift))
        g.grid(rf, 14, 28); g.flush(solid=0.018)
        g = Geo("cab_roof_d", m_ if S == 13 else T["soot"], parent=B)
        for u in (0.02, 0.35, 0.68, 0.98):
            for k in range(30):
                p = rf(u, (k + 0.5) / 30, 0.012); g.rivet(p, (0, 0, 1), 0.013)
        # havalandırma kapağı
        c = rf(0.45, 0.5); g.box(c.x, 0, c.z + 0.05, 0.75, 0.62, 0.07); g.box(c.x + 0.03, 0.02, c.z + 0.1, 0.8, 0.66, 0.02)
        for q in (-1, 1):
            g.beam(rf(0.0, 0.5 + q * 0.499, -0.02), rf(1.0, 0.5 + q * 0.499, -0.02), 0.03, 0.05)
        g.flush()
        # ön duvar (gözetleme camları)
        g = Geo("cab_front", m_, parent=B, bevel=0.0)
        for s in (-1, 1):
            g.box(2.24, s * 1.12, 2.0, 0.02, 0.56, 1.1); g.box(2.24, s * 1.1, 3.18, 0.02, 0.6, 0.3); g.box(2.24, s * 1.33, 2.75, 0.02, 0.1, 0.5); g.box(2.24, s * 0.86, 2.75, 0.02, 0.08, 0.5)
            if S >= 14:
                g.use(T["glass"]).box(2.235, s * 1.09, 2.8, 0.01, 0.4, 0.46); g.use(m_)
        g.box(2.24, 0, 3.4, 0.02, 1.7, 0.45); g.flush()
        g = Geo("cab_win", T["dark"], parent=B); g.box(1.2, w - 0.4, 2.7, 1.9, 0.02, 1.0)
        if S >= 14:       # sürgü pencere, kol dayama, plaka, kırmızı çizgi
            g.use(T["glass"]).box(0.95, w + 0.018, 2.79, 0.42, 0.012, 0.52); g.use(T["wood_dk"]).box(1.17, w + 0.09, 2.47, 0.98, 0.12, 0.04); g.box(1.17, w + 0.02, 2.79, 0.03, 0.03, 0.55)
        g.flush()
        if S >= 14:
            g = Geo("cab_plate", T["red"], parent=B, bevel=0.006); g.box(1.15, w + 0.048, 2.0, 0.95, 0.02, 0.27); g.use(T["brass"])
            for (cx, cz, sx, sz) in ((1.15, 2.135, 0.97, 0.022), (1.15, 1.865, 0.97, 0.022), (0.665, 2.0, 0.022, 0.29), (1.635, 2.0, 0.022, 0.29)):
                g.box(cx, w + 0.055, cz, sx, 0.02, sz)
            g.flush(); text("45171", (1.15, w + 0.062, 2.0), (1, 0, 0), (0, 0, 1), 0.25, T["white"], "Oswald-Bold.ttf", 0.0, 1, parent=B)
            text("TCDD", (0.36, w + 0.045, 2.78), (1, 0, 0), (0, 0, 1), 0.15, camp.MAT["paint_w"], "Oswald-Bold.ttf", 0.0, 1, parent=B)
        g = Geo("cab_rails", T["steel"] if S >= 14 else m_, parent=B)
        for x in (-0.02, 0.6):
            if x > 0:
                continue
            g.tube([(x, w + 0.03, 1.6), (x - 0.02, w + 0.1, 1.65), (x - 0.02, w + 0.1, 2.9), (x, w + 0.03, 2.95)], 0.016, 8)
        g.flush()
    # kabin içi: kazan arkası, kollar (sac yokken görünür)
    if not new:
        g = Geo("backhead", finish(13), parent=B, bevel=0.01)
        for (y, z, r) in ((0.4, 2.5, 0.11), (0.62, 2.2, 0.08), (-0.2, 2.6, 0.1), (0.1, 2.75, 0.07)):
            g.lathe((2.12, y, z), (-1, 0, 0), [(0, r * 0.5), (0.1, r * 0.5), (0.1, r), (0.13, r)], 16)
        g.tube([(1.95, -0.5, 2.6), (1.9, 0.0, 2.72), (1.9, 0.5, 2.62)], 0.02, 8); g.box(0.5, 0.95, 1.85, 0.4, 0.45, 0.5)
        g.flush()


def lamps_front(B):
    S = STEP
    if S < 14:
        return
    on = T["lens_on"] if S >= 24 else T["lens"]
    g = Geo("lamps", T["black"], parent=B)
    pos = [(9.8, 0.95, 1.62, 0.13), (9.8, -0.95, 1.62, 0.13)] + ([] if S >= 19 else [(9.28, 0, ZB + RB + 0.24, 0.13)])
    for (x, y, z, r) in pos:
        g.use(T["black"]).lathe((x - 0.12, y, z), (1, 0, 0), [(0, 0.06), (0.03, r * 0.95), (0.2, r), (0.21, r * 1.1), (0.24, r * 1.1), (0.24, r * 0.92)], 22, close=True)
        g.use(on).lathe((x + 0.118, y, z), (1, 0, 0), [(0, r * 0.92), (0.02, r * 0.5), (0.025, 0.001)], 22, close=False)
        g.use(T["black"]).cyl((x, y, z + r), (x, y, z + r + 0.07), 0.035, n=10); g.box(x, y, z - r - 0.03, 0.12, 0.05, 0.1)
        if S >= 24:
            lamp(x + 0.45, camp.T1 + y, RZ + z, (1.0, 0.78, 0.5), 40, 0.06)
    g.flush()


def plough(B):
    if STEP < 17:
        return
    m_ = T["armor3"] if STEP < 18 else T["armor"]
    g = Geo("plough", m_, parent=B, sharp=40)
    zt, zb = 1.42, 0.06

    def face(s):
        def f(u, v):          # u: burundan yana, v: alttan üste
            y = s * 1.52 * u
            back = 0.95 * u ** 1.15
            curl = 0.34 * (1 - v) ** 2.2 * (1 - 0.55 * u)
            return Vector((10.62 + 0.42 - back + curl - 0.2 * v * (1 - u), y, zb + (zt - zb) * v * (1 - 0.12 * u)))
        return f
    for s in (-1, 1):
        g.grid(face(s), 26, 18)
    g.flush(solid=0.03)
    g = Geo("plough_d", T["armor2"], parent=B, bevel=0.006, seg=1)
    for s in (-1, 1):
        f = face(s)
        for u in (0.3, 0.62, 0.95):
            pts = [f(u, v / 7) + Vector((0.03, s * 0.03, 0)) for v in range(8)]
            for a, b_ in zip(pts[:-1], pts[1:]):
                g.beam(a, b_, 0.05, 0.035, up=(1, s * 0.6, 0))
        for v in (0.06, 0.9):
            for k in range(15):
                p = f(0.05 + k * 0.063, v); g.rivet(p + Vector((0.016, s * 0.014, 0)), (1, s * 0.7, 0.1), 0.021)
        g.use(T["steel"])
        for k in range(8):     # alt kenarda değiştirilebilir kesici dişler
            p = f(0.06 + k * 0.125, 0.0); g.box(p.x + 0.03, p.y, p.z + 0.03, 0.05, 0.15, 0.12, rot_z(s * 0.55))
        g.use(T["armor2"])
        g.beam((9.9, s * 0.7, 1.3), f(0.45, 0.8), 0.07, 0.07); g.beam((9.9, s * 0.7, 0.9), f(0.45, 0.25), 0.07, 0.07); g.beam((9.9, s * 1.25, 1.15), f(0.9, 0.6), 0.06, 0.06)
    g.beam(face(1)(0, 0) + Vector((0.02, 0, 0)), face(1)(0, 1) + Vector((0.02, 0, 0.02)), 0.08, 0.05, up=(1, 0, 0))
    g.flush()
    if STEP >= 18:       # uyarı çizgileri (soluk beyaz)
        g = Geo("plough_paint", camp.MAT["paint_w"], parent=B)
        for s in (-1, 1):
            f = face(s)
            for k in range(3):
                u0 = 0.12 + k * 0.29
                g.grid(lambda u, v, u0=u0: f(u0 + 0.1 * u + 0.16 * v, 0.34 + 0.44 * v) + Vector((0.02, s * 0.016, 0)), 3, 8)
        g.flush()


def slit(g, x, y, z, s=1, w=0.34, axis="y"):
    """Mazgal: koyu yarık + kaynaklı çerçeve + açık sürgü kapağı."""
    g.use(T["dark"]).box(x, y + s * 0.012, z, w, 0.012, 0.085)
    g.use(T["steel_old"])
    for dz in (-0.062, 0.062):
        g.box(x, y + s * 0.024, z + dz, w + 0.1, 0.035, 0.032)
    for dx in (-w / 2 - 0.035, w / 2 + 0.035):
        g.box(x + dx, y + s * 0.024, z, 0.032, 0.035, 0.15)
    g.box(x, y + s * 0.05, z - 0.13, w * 0.9, 0.014, 0.1, Matrix.Rotation(-0.35 * s, 3, "X"))


def armour(B):
    S = STEP
    if S < 18:
        return
    rs = random.Random(18)
    pal = [T["armor"], T["armor2"], T["armor3"], T["armor"]]
    g = Geo("arm", T["armor"], parent=B, bevel=0.007, seg=1)
    w = T["weld"] if S == 18 else T["steel_old"]
    for s in (1, -1):
        x = 2.36; k = 0
        while x < 7.55:
            L = rs.uniform(0.82, 1.18); L = min(L, 7.65 - x); h = rs.uniform(0.72, 0.86); y = s * (1.30 + 0.014 * (k % 2)); z0 = 1.66
            t = rs.gauss(0, 0.008)
            R = Matrix.Rotation(t, 3, "Y") @ Matrix.Rotation(-s * 0.05, 3, "X").inverted()
            cx, cz = x + L / 2, z0 + h / 2
            cut = 0.13 if k % 2 == 0 else 0.0
            pts = [(-L / 2, 0, -h / 2), (L / 2 + 0.03, 0, -h / 2), (L / 2 + 0.03, 0, h / 2 - cut), (L / 2 + 0.03 - cut, 0, h / 2), (-L / 2 + cut, 0, h / 2), (-L / 2, 0, h / 2 - cut)]
            c = Vector((cx, y, cz))
            g.use(pal[(k + (s < 0)) % 4]).poly([c + R @ Vector(p) for p in pts], R @ Vector((0, s * 0.02, 0)))
            for (qx, qz) in [(-L / 2 + 0.06 + i * (L - 0.1) / 6, q * (h / 2 - 0.055)) for i in range(7) for q in (-1, 1)]:
                if abs(qz - (h / 2 - 0.055)) < 0.01 and (qx < -L / 2 + cut or qx > L / 2 - cut):
                    continue
                g.use(T["steel_old"]).rivet(c + R @ Vector((qx, s * 0.02, qz)), (0, s, 0), 0.021)
            if s > 0:
                g.use(w).tube([c + R @ Vector((L / 2 + 0.03, s * 0.026, -h / 2 + h * i / 10 + rs.uniform(-0.01, 0.01))) for i in range(11)], [0.011 + 0.004 * (i % 2) for i in range(11)], 6)
            if S >= 19 and k in (1, 3, 5):
                slit(g, cx, y + s * 0.02, cz + 0.12, s, 0.3)
            g.use(T["armor2"])       # arkadaki payanda
            g.beam((cx, s * 0.95, 1.74), (cx, y - s * 0.02, 2.3), 0.03, 0.05)
            x += L - 0.02; k += 1
        # kabin levhaları
        yy = s * 1.44
        g.use(T["armor2"]).box(1.72, yy, 2.02, 1.02, 0.022, 0.92); g.use(T["armor"]).box(0.6, yy + s * 0.006, 1.98, 1.2, 0.022, 0.82); g.use(T["armor3"]).box(1.17, yy + s * 0.02, 2.82, 1.12, 0.022, 0.64)
        for (x0, x1, z0, z1) in ((0.05, 1.14, 1.63, 2.33), (1.27, 2.18, 1.62, 2.42), (0.67, 1.67, 2.56, 3.08)):
            for i in range(8):
                for zz in (z0, z1):
                    g.use(T["steel_old"]).rivet((x0 + (x1 - x0) * i / 7, yy + s * 0.032, zz), (0, s, 0), 0.02)
        if S >= 19:
            slit(g, 1.17, yy + s * 0.03, 2.86, s, 0.52)
    # kazan üstü sırt levhaları (kubbe ile kabin arası)
    for (a, b_, m2) in ((3.95, 4.72, "armor"), (5.5, 5.9, "armor3"), (6.72, 8.05, "armor2")):
        for deg0, deg1 in ((34, 66),):
            n = 6; pts = []
            vs = []
            for lift in (0.03, 0.055):
                for j in range(n + 1):
                    for xx in (a, b_):
                        p, _ = on_barrel(xx, deg0 + (deg1 - deg0) * j / n, RB + lift); vs.append(p)
            bb = 2 * (n + 1)
            fs = [f for j in range(n) for f in ((bb + 2 * j, bb + 2 * j + 1, bb + 2 * j + 3, bb + 2 * j + 2), (2 * j, 2 * j + 2, bb + 2 * j + 2, bb + 2 * j), (2 * j + 1, bb + 2 * j + 1, bb + 2 * j + 3, 2 * j + 3))] + [(0, bb, bb + 1, 1), (2 * n, 2 * n + 1, bb + 2 * n + 1, bb + 2 * n)]
            g.use(T[m2]).add(vs, fs)
            for d in (deg0 + 4, deg1 - 4):
                p0, n_ = on_barrel(a + 0.06, d, RB + 0.055); p1, _ = on_barrel(b_ - 0.06, d, RB + 0.055); g.use(T["steel_old"]).rivets(p0, p1, 0.13, n_, 0.019)
    # duman kutusu yanına levha, silindir önü siperi
    g.use(T["armor3"]).box(8.35, 1.42, 1.18, 1.35, 0.022, 0.82, Matrix.Rotation(0.01, 3, "Y"))
    for i in range(9):
        for zz in (0.84, 1.52):
            g.use(T["steel_old"]).rivet((7.76 + i * 0.147, 1.432, zz), (0, 1, 0), 0.02)
    g.beam((7.8, 1.2, 1.55), (7.8, 1.42, 1.5), 0.05, 0.04); g.beam((8.9, 1.2, 1.55), (8.9, 1.42, 1.5), 0.05, 0.04)
    g.flush()


def searchlight(B):
    if STEP < 19:
        return
    zc = ZB + RB + 0.06
    x0 = 9.2
    g = Geo("search", T["armor2"], parent=B, bevel=0.0)
    g.cyl((x0, 0, zc - 0.04), (x0, 0, zc + 0.12), 0.05, n=14); g.box(x0, 0, zc + 0.0, 0.3, 0.4, 0.03)
    for s in (-1, 1):
        g.beam((x0, s * 0.02, zc + 0.1), (x0, s * 0.3, zc + 0.14), 0.05, 0.02, up=(1, 0, 0)); g.beam((x0, s * 0.3, zc + 0.13), (x0, s * 0.3, zc + 0.42), 0.05, 0.02, up=(1, 0, 0))
    d = Vector((1, 0, -0.1)).normalized(); c = Vector((x0, 0, zc + 0.4))
    g.lathe(c - d * 0.17, d, [(0, 0.001), (0.01, 0.12), (0.07, 0.22), (0.32, 0.27), (0.33, 0.29), (0.37, 0.29), (0.37, 0.265)], 32, close=False)
    for k in range(6):
        g.lathe(c - d * (0.1 - k * 0.035), d, [(0, 0.24 + k * 0.004), (0, 0.262 + k * 0.004), (0.01, 0.262 + k * 0.004), (0.01, 0.24 + k * 0.004)], 28, close=False)
    g.use(T["lens_on"] if STEP >= 24 else T["lens"]).lathe(c + d * 0.17, d, [(0, 0.265), (0.02, 0.15), (0.028, 0.001)], 28, close=False)
    g.use(T["steel"])
    for k in range(-2, 3):
        g.beam(c + d * 0.215 + Vector((0, k * 0.095, -0.24 * math.sqrt(1 - (k * 0.35) ** 2))), c + d * 0.215 + Vector((0, k * 0.095, 0.24 * math.sqrt(1 - (k * 0.35) ** 2))), 0.012, 0.012)
    g.use(T["cable"]).tube([(x0 - 0.1, 0.1, zc + 0.3), (x0 - 0.3, 0.3, zc + 0.05), (8.6, 0.55, zc - 0.12), (7.0, 0.62, ZB + 0.62), (4.4, 0.6, ZB + 0.66), (2.4, 0.6, ZB + 0.8)], 0.013, 6)
    g.flush()
    if STEP >= 24:
        lamp(x0 + 0.6, camp.T1, RZ + zc + 0.34, (1.0, 0.85, 0.62), 60, 0.1)


def tender(TN):
    """Yerel: X -6.0..-0.35."""
    S = STEP; rs = random.Random(33)
    x0, x1, w, zb, zt = -5.95, -0.45, 1.36, 1.16, 2.55
    m_ = T["crust"] if S == 0 else (T["scraped"] if S < 15 else T["black"])
    um = T["crust"] if S == 0 else (T["scraped"] if S < 11 else T["black"])
    # şasi ve üç dingil
    g = Geo("t_frame", um, parent=TN, bevel=0.01)
    for s in (-1, 1):
        g.box(-3.2, s * 1.0, 0.92, 5.6, 0.04, 0.42)
        g.box(-3.2, s * 1.03, 1.12, 5.6, 0.12, 0.03)
        g.rivets((-5.9, s * 1.022, 1.05), (-0.5, s * 1.022, 1.05), 0.16, (0, s, 0), 0.017); g.rivets((-5.9, s * 1.022, 0.76), (-0.5, s * 1.022, 0.76), 0.16, (0, s, 0), 0.017)
        for x in (-5.0, -3.2, -1.4):
            stock.axlebox(g, x, s * 1.04, 0.5, s); stock.leaf_spring(g, x, s * 1.12, 0.72, 1.0, 9, 0.09)
        for x in (-0.65, -5.75):
            for sx in (-0.17, 0.17):
                g.beam((x + sx, s * 1.34, 1.15), (x + sx, s * 1.34, 0.42), 0.012, 0.045)
            for z in (0.45, 0.8):
                g.box(x, s * 1.36, z, 0.36, 0.18, 0.02)
    g.box(-5.98, 0, 1.0, 0.06, 2.66, 0.5); g.box(-0.42, 0, 1.0, 0.06, 2.5, 0.4)
    g.flush()
    g = Geo("t_wheels", T["steel_old"], parent=TN, sharp=40)
    for x in (-5.0, -3.2, -1.4):
        stock.wheelset(g, x, 0.5, 0.5, spokes=10, mats=(T["steel"] if S >= 11 else T["steel_old"], T["red"] if S >= 15 else (T["scraped"] if S else T["crust"])), ang=x)
    stock.buffers(g, -6.0, 1.08, -1, T["steel_old"], um, 0.88, 0.2); stock.coupling(g, -6.0, 1.08, -1, um)
    if S >= 4:       # çeki demiri
        g.use(um).beam((-0.5, 0, 0.95), (0.05, 0, 0.95), 0.2, 0.06)
    g.flush()
    # su tankı yan sacları
    for s in (-1, 1):
        g = Geo("t_side", m_, parent=TN, sharp=40)
        hol = [(-4.35, 1.98, 0.42), (-1.55, 1.55, 0.13), (-2.75, 2.2, 0.09)] if s > 0 and S < 15 else []
        pf = lambda q, s=s: (s * w, zb + q, s, 0.0)
        shell(g, x0, x1, pf, zt - zb, [(hx, hz - zb, r) for (hx, hz, r) in hol], [(-3.4, 0.9, 0.55, 0.06), (-0.9, 0.5, 0.4, 0.04)] if S < 15 else [], seed=41)
        g.flush(solid=0.012)
        g = Geo("t_riv", m_, parent=TN)
        yy = s * (w + 0.008)
        for z in (zb + 0.05, zb + 0.1, zt - 0.05):
            g.rivets((x0 + 0.05, yy, z), (x1 - 0.05, yy, z), 0.085, (0, s, 0), 0.0145)
        for x in (x0 + 0.05, -4.12, -4.06, -2.3, -2.24, x1 - 0.05):
            if s > 0 and S < 15 and -4.3 < x < -4.0:
                g.rivets((x, yy, zb + 0.14), (x, yy, 1.55), 0.085, (0, s, 0), 0.0145); g.rivets((x, yy, 2.42), (x, yy, zt - 0.06), 0.085, (0, s, 0), 0.0145); continue
            g.rivets((x, yy, zb + 0.14), (x, yy, zt - 0.06), 0.085, (0, s, 0), 0.0145)
        g.box((x0 + x1) / 2, s * (w + 0.015), zt, x1 - x0, 0.05, 0.05)
        g.flush()
    if S >= 16:
        g = Geo("t_in", T["dark"], parent=TN); g.box(-3.2, 0, 1.75, 5.3, 2.4, 1.2); g.flush()
    else:            # boş kömürlük: eğimli taban, bölme sacı, dipte pas pulu, kömür kırığı, çöp
        g = Geo("t_in", T["rust_dk"] if S < 15 else T["black"], parent=TN)
        g.box(-3.2, 0, zb + 0.05, 5.3, 2.4, 0.06); g.box(-4.02, 0, (zb + zt) / 2, 0.02, 2 * w - 0.06, zt - zb)
        sl = lambda x: 1.45 + (-0.6 - x) / 3.4 * 0.62
        g.poly([(-0.58, -w + 0.03, sl(-0.58)), (-0.58, w - 0.03, sl(-0.58)), (-4.0, w - 0.03, sl(-4.0)), (-4.0, -w + 0.03, sl(-4.0))], (0, 0, -0.02))
        for x in (-1.3, -2.2, -3.1):
            g.box(x, 0, sl(x) + 0.02, 0.05, 2 * w - 0.08, 0.04)
        r3 = random.Random(61)
        for k in range(230 if S < 15 else 40):
            x, y = -0.65 - abs(r3.gauss(0, 1.3)) % 3.2, r3.uniform(-1, 1) * (w - 0.12); vs, fs = camp._rock(r3); s_ = r3.uniform(0.03, 0.13); R = Euler((r3.uniform(0, 6), r3.uniform(0, 6), r3.uniform(0, 6))).to_matrix()
            g.use(r3.choice([T["coal"], T["coal"], T["rust_dk"], camp.MAT["brick"], camp.MAT["pebble"]]) if S < 15 else T["coal"]); c = Vector((x, y, sl(x) + s_ * 0.3)); g.add([tuple(c + R @ (Vector(q) * s_)) for q in vs], fs)
        g.flush()
    # uçlar, üst sac, kömürlük tahta/sac yükseltmesi
    g = Geo("t_top", m_, parent=TN, bevel=0.008)
    for x in (x0, x1):
        g.box(x, 0, (zb + zt) / 2, 0.02, 2 * w, zt - zb)
    g.box(-5.0, 0, zt - 0.01, 1.9, 2 * w, 0.02)
    g.rivets((x0 - 0.012, -w + 0.05, zb + 0.06), (x0 - 0.012, w - 0.05, zb + 0.06), 0.09, (-1, 0, 0), 0.014)
    zc = 3.08 if S >= 15 else 2.95
    if S == 0:
        g.box(-3.0, -w + 0.1, zt + 0.2, 1.8, 0.02, 0.4, Matrix.Rotation(0.3, 3, "X"))
    else:
        for s in (-1, 1):
            if S >= 15 or s < 0:
                g.poly([(-4.05, s * (w - 0.02), zt), (-0.5, s * (w - 0.02), zt), (-0.5, s * (w - 0.02), zc - 0.3), (-0.9, s * (w - 0.02), zc), (-4.05, s * (w - 0.02), zc)], (0, s * 0.018, 0))
                g.rivets((-4.0, s * (w + 0.004), zc - 0.05), (-0.95, s * (w + 0.004), zc - 0.05), 0.12, (0, s, 0), 0.013); g.rivets((-4.0, s * (w + 0.004), zt + 0.06), (-0.55, s * (w + 0.004), zt + 0.06), 0.12, (0, s, 0), 0.013)
                for x in (-3.4, -2.2, -1.1):
                    g.box(x, s * (w + 0.02), (zt + zc) / 2 - 0.03, 0.06, 0.03, zc - zt - 0.08)
        g.box(-4.05, 0, (zt + zc) / 2, 0.025, 2 * w - 0.05, zc - zt)
    # su doldurma ağzı, kapak, merdiven, alet dolabı
    g.cyl((-5.35, 0.25, zt), (-5.35, 0.25, zt + 0.16), 0.27, n=24); g.lathe((-5.35, 0.25, zt + 0.16), (0, 0, 1), [(0, 0.29), (0.025, 0.29), (0.05, 0.1), (0.055, 0.001)], 24, close=False)
    g.beam((-5.62, 0.25, zt + 0.19), (-5.08, 0.25, zt + 0.19), 0.04, 0.03)
    for q in (-0.75, -0.42):
        g.cyl((x0 - 0.06, q, 1.0), (x0 - 0.06, q, zt + 0.35), 0.015, n=6)
    for k in range(6):
        g.cyl((x0 - 0.06, -0.75, 1.15 + k * 0.28), (x0 - 0.06, -0.42, 1.15 + k * 0.28), 0.012, n=6)
    g.flush()
    if S == 15 or S >= 15:
        g = Geo("t_patch", T["primer"] if S == 15 else T["black"], parent=TN, bevel=0.006)
        for (px, pz, pw, ph) in ((-4.35, 1.98, 1.15, 0.98), (-1.55, 1.55, 0.42, 0.4), (-2.75, 2.2, 0.32, 0.32)):
            g.use(T["primer"] if S == 15 else T["black"]).box(px, w + 0.02, pz, pw, 0.018, ph); g.use(T["steel"] if S == 15 else T["black"])
            for i in range(int(pw / 0.09) + 1):
                for q in (-1, 1):
                    g.rivet((px - pw / 2 + 0.035 + i * (pw - 0.07) / int(pw / 0.09), w + 0.029, pz + q * (ph / 2 - 0.035)), (0, 1, 0), 0.016)
            for i in range(1, int(ph / 0.09)):
                for q in (-1, 1):
                    g.rivet((px + q * (pw / 2 - 0.035), w + 0.029, pz - ph / 2 + 0.035 + i * (ph - 0.07) / int(ph / 0.09)), (0, 1, 0), 0.016)
        g.flush()
        if S < 24:
            text("TCDD", (-2.55, w + 0.03, 1.86), (1, 0, 0), (0, 0, 1), 0.42, T["white"], "Oswald-Bold.ttf", 0.0, 3, parent=TN)
        else:
            text("SON TREN", (-3.0, w + 0.035, 1.86), (1, 0, 0), (0, 0, 1), 0.62, T["white"], "BlackOpsOne.ttf", 0.12, 3, parent=TN)
    if S >= 16:       # kömür
        g = Geo("t_coal", T["coal"], parent=TN, sharp=20)
        r2 = random.Random(7)
        hf = lambda u, v: 2.62 + 0.62 * math.sin(PI * min(1, u * 1.05)) ** 0.6 * (1 - (2 * v - 1) ** 4) + 0.08 * math.sin(u * 9 + v * 4)
        g.grid(lambda u, v: Vector((-3.98 + 3.35 * u, -1.28 + 2.56 * v, hf(u, v))), 30, 24)
        for k in range(620):
            u, v = r2.random(), r2.random(); vs, fs = camp._rock(r2); s_ = r2.uniform(0.08, 0.2); R = Euler((r2.uniform(0, 6), r2.uniform(0, 6), r2.uniform(0, 6))).to_matrix()
            c = Vector((-3.95 + 3.3 * u, -1.25 + 2.5 * v, hf(u, v) + s_ * 0.15)); g.add([tuple(c + R @ (Vector(q) * s_)) for q in vs], fs)
        g.flush()
        model("rusted_spade_01", -1.5, 0.5, 3.12, 0.8, 1.0, tilt=(0.9, 0.2), parent=TN)
    if S >= 18:       # tender yan zırhı
        g = Geo("t_arm", T["armor"], parent=TN, bevel=0.006, seg=1)
        for s in (-1, 1):
            for (cx, L, z0, h, mm) in ((-5.35, 1.15, 1.24, 1.18, "armor2"), (-0.98, 0.98, 1.24, 1.12, "armor3")):
                g.use(T[mm]).box(cx, s * (w + 0.045), z0 + h / 2, L, 0.022, h)
                for i in range(7):
                    for zz in (z0 + 0.06, z0 + h - 0.06):
                        g.use(T["steel_old"]).rivet((cx - L / 2 + 0.06 + i * (L - 0.12) / 6, s * (w + 0.057), zz), (0, s, 0), 0.02)
                if S >= 19:
                    slit(g, cx, s * (w + 0.057), z0 + 0.78, s, 0.3)
        g.flush()
    if S >= 20:
        turret(TN, zt)


def turret(TN, zt):
    """Tenderin arkasında kum torbalı makineli yuvası."""
    cx, cy = -5.02, 0.0; z0 = zt + 0.1
    g = Geo("tur_base", T["armor2"], parent=TN, bevel=0.01)
    g.lathe((cx, cy, zt), (0, 0, 1), [(0, 0.95), (0.1, 0.95), (0.1, 0.001)], 36, close=False)
    for k in range(24):
        a = k * PI / 12; g.rivet((cx + math.cos(a) * 0.9, cy + math.sin(a) * 0.9, zt + 0.1), (0, 0, 1), 0.02)
    g.flush()
    rs = random.Random(5)
    g = Geo("tur_bags", T["sand"], parent=TN, sharp=70)
    for row in range(4):
        n = 10
        for k in range(n):
            a = 2 * PI * (k + 0.5 * (row % 2)) / n
            if row >= 2 and abs(math.atan2(math.sin(a), math.cos(a)) - 0.55) < 0.32:        # namlu boşluğu (sağ-ön)
                continue
            g.use(T["sand"] if rs.random() < 0.7 else T["sand2"]); sandbag(g, cx + math.cos(a) * 0.86, cy + math.sin(a) * 0.86, z0 + row * 0.145, a + PI / 2, rs, 0.6, 0.33)
    g.flush()
    g = Geo("mg", T["iron"], parent=TN, bevel=0.004)
    c = Vector((cx + 0.1, cy + 0.06, z0 + 0.72)); d = Vector((math.cos(0.55), math.sin(0.55), 0.04)).normalized(); q = Vector((-d.y, d.x, 0))
    for a in (0.55 + PI, 0.55 + 0.9, 0.55 - 0.9):
        g.cyl(c - Vector((0, 0, 0.06)), (c.x + math.cos(a) * 0.42, c.y + math.sin(a) * 0.42, z0 + 0.05), 0.018, n=8)
    g.beam(c - d * 0.32, c + d * 0.3, 0.1, 0.15); g.lathe(c + d * 0.3 + Vector((0, 0, 0.02)), d, [(0, 0.055), (0.55, 0.055), (0.56, 0.03), (0.72, 0.026), (0.73, 0.04), (0.8, 0.04)], 14)
    g.use(T["armor2"])
    n = d
    for s in (-1, 1):      # iki parçalı kalkan
        o = c + d * 0.28 + q * s * 0.24
        g.beam(o - Vector((0, 0, 0.26)), o + Vector((0, 0, 0.3)), 0.4, 0.014, up=d)
    g.use(T["steel_old"]).beam(c - d * 0.32, c - d * 0.42 + Vector((0, 0, 0.03)), 0.03, 0.1)
    g.flush()
    model("ammo_box", cx + 0.02, cy + 0.38, z0, 0.6, 0.95, parent=TN)


# ------------------------------------------------------------------ bağlı vagonlar (21+)
def wagons(root):
    S = STEP
    if S < 21:
        return
    M2 = dict(camp.MAT)
    a = anchor("coach1", -9.7, 0, 0.0, parent=root)
    inf = stock.coach(M2, 6.1, parent=a, seed=12, win="plate" if S >= 22 else "glass", armor=T["armor"])
    stock.roof(M2, 6.1, inf["W"], inf["zt"], inf["rise"], camp.MAT["felt"], parent=a, seed=5)
    text("TCDD", (0.9, inf["f"] + 0.022, 1.48), (1, 0, 0), (0, 0, 1), 0.3, camp.MAT["paint_w"], "Oswald-Bold.ttf", 0.0, 4, parent=a)
    b = anchor("wag2", -16.25, 0, 0.0, parent=root)
    i2 = stock.freight(M2, 6.0, parent=b, seed=15, opening=1.7, door_shift=-0.1 if S < 23 else 1.5)
    stock.roof(M2, 6.0, i2["W"], i2["zt"], i2["rise"], camp.MAT["corr_b"], parent=b, seed=6, vents=0)
    text("TCDD", (-1.9, i2["f"] + 0.0, 2.2), (1, 0, 0), (0, 0, 1), 0.34, camp.MAT["paint_w"], "Oswald-Bold.ttf", 0.0, 4, parent=b)
    if S >= 22:
        g = Geo("w_arm", T["armor"], parent=a, bevel=0.006, seg=1)
        for s in (1, -1):
            y = s * (inf["f"] + 0.04)
            for k, (cx, L) in enumerate(((-0.95, 1.7), (0.85, 1.75), (2.35, 1.2))):
                g.use(T[("armor3", "armor2", "armor")[k]]).box(cx, y, 1.45, L, 0.022, 0.66, Matrix.Rotation(0.006 * (k - 1), 3, "Y"))
                for i in range(9):
                    for zz in (1.17, 1.73):
                        g.use(T["steel_old"]).rivet((cx - L / 2 + 0.06 + i * (L - 0.12) / 8, y + s * 0.011, zz), (0, s, 0), 0.02)
        g.flush()
        g = Geo("w2_arm", T["armor"], parent=b, bevel=0.006, seg=1)
        for s in (1, -1):
            y = s * (i2["f"] + 0.06)
            for k, cx in enumerate((-2.2, 2.2)):
                g.use(T[("armor2", "armor3")[k]]).box(cx, y, 1.9, 1.3, 0.022, 0.95); slit(g, cx, y + s * 0.011, 2.1, s, 0.4)
        g.flush()
    if S >= 23:
        supplies(root, a, b, inf, i2)


def supplies(root, a, b, inf, i2):
    rs = random.Random(23)
    z = inf["zt"] + inf["rise"] + 0.03
    g = Geo("sup_crates", T["wood"], parent=a, bevel=0.006, seg=1)
    for (x, y, sx, sy, sz, m_) in ((-1.9, 0.12, 0.8, 0.7, 0.42, "wood"), (-1.05, 0.1, 0.7, 0.75, 0.5, "wood_new"), (0.95, 0.1, 0.9, 0.65, 0.4, "plank"), (1.95, 0.05, 0.75, 0.75, 0.5, "wood"), (1.02, 0.1, 0.7, 0.55, 0.82, "wood_new")):
        camp.crate(g.use(T[m_]), x, y, z - 0.06, sx, sy, sz, rs.gauss(0, 0.06), rs)
    for q in (-0.75, 0.75):        # tavan korkuluğu
        g.use(T["rust_dk"]).beam((-2.6, q, z + 0.12), (2.6, q, z + 0.12), 0.03, 0.03)
        for k in range(7):
            g.beam((-2.6 + k * 0.866, q, z - 0.2), (-2.6 + k * 0.866, q, z + 0.12), 0.025, 0.025, up=(1, 0, 0))
    g.flush()
    g = Geo("sup_tarp", T["canvas"], parent=a, sharp=60)
    g.grid(lambda u, v: Vector((-2.35 + 1.75 * u, -0.72 + 1.62 * v, z + 0.5 - 0.42 * abs(2 * v - 1) ** 3 - 0.35 * abs(2 * u - 1) ** 6 + 0.03 * math.sin(u * 11) * math.sin(v * 7))), 26, 24); g.flush(solid=0.008)
    for x in (-2.0, -1.4, -0.9):
        cable((x, 0.95, z - 0.05), (x + 0.05, -0.8, z - 0.05), -0.42, 0.01, T["rope"], 16, parent=a)
    model("old_tyre", 2.55, 0.05, z + 0.06, 0.3, 1.0, tilt=(PI / 2, 0), parent=a)
    for k, n in enumerate(("metal_jerrycan_green", "metal_jerrycan", "metal_jerrycan_green")):
        model(n, 0.2 + k * 0.24, 0.3, z - 0.05, 0.2, 1.0, parent=a)
    # tenderin arkasına ve sahanlığa bağlanmış yük
    model("ammo_box", 3.0, 1.16, 1.74, 0.1, 1.0, parent=root); model("ammo_box", 3.32, 1.16, 1.74, -0.05, 1.0, parent=root)


# ------------------------------------------------------------------ iş ortamı (adıma göre)
def prop(fn, *a, **k):
    """Üretilen nesneleri PROPS'a kaydeder."""
    before = set(bpy.data.objects)
    r = fn(*a, **k)
    PROPS.extend(o for o in bpy.data.objects if o not in before)
    return r


def jack(g, x, y, z0, h):
    g.use(T["iron"]).box(x, y, z0 + 0.03, 0.34, 0.34, 0.05); g.lathe((x, y, z0 + 0.05), (0, 0, 1), [(0, 0.14), (h * 0.55, 0.08), (h * 0.55, 0.1), (h * 0.62, 0.1)], 16)
    g.use(T["steel"]).cyl((x, y, z0 + h * 0.6), (x, y, z0 + h - 0.05), 0.045, n=12); g.cyl((x, y, z0 + h - 0.06), (x, y, z0 + h), 0.09, n=14)
    g.use(T["steel_old"]).cyl((x - 0.1, y + 0.05, z0 + h * 0.72), (x + 0.75, y + 0.45, z0 + h * 0.74), 0.017, n=8)


def cribbing(g, x, y, z0, z1, rs, L=0.95):
    n = max(1, int(round((z1 - z0) / 0.16))); t = (z1 - z0) / n
    for k in range(n):
        for q in (-1, 1):
            if k % 2:
                g.box(x + q * L * 0.33 + rs.gauss(0, 0.015), y, z0 + (k + 0.5) * t, 0.2, L + rs.uniform(-0.06, 0.1), t - 0.004, rs.gauss(0, 0.03))
            else:
                g.box(x, y + q * L * 0.33 + rs.gauss(0, 0.015), z0 + (k + 0.5) * t, L + rs.uniform(-0.06, 0.1), 0.2, t - 0.004, rs.gauss(0, 0.03))


def scaffold(x0, x1, y0, y1, zs, rs, H=1.2):
    g = Geo("scaf", T["rust"], bevel=0.0)
    n = max(1, int(round((x1 - x0) / 1.7)))
    top = zs[-1] + 0.95
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        for y in (y0, y1):
            g.use(T["rust"] if (i + (y > y0)) % 2 else T["steel_old"]).cyl((x, y, -0.05), (x + rs.gauss(0, 0.01), y, top), 0.026, n=9)
            for z in zs:
                g.use(T["iron"]).box(x, y, z - 0.03, 0.08, 0.08, 0.08)
        for z in zs:
            g.use(T["steel_old"]).cyl((x, y0 - 0.12, z - 0.04), (x, y1 + 0.12, z - 0.04), 0.024, n=8)
    for z in zs + [top - 0.05, top - 0.5]:
        for y in ((y0, y1) if z in zs else (y1,)):
            g.use(T["steel_old"]).cyl((x0 - 0.2, y, z - 0.06 if z in zs else z), (x1 + 0.2, y, z - 0.06 if z in zs else z), 0.024, n=8)
    g.cyl((x0, y1 + 0.04, 0.1), (x1, y1 + 0.04, zs[-1]), 0.022, n=8)
    g.use(T["plank"])
    for z in zs:
        m_ = int((y1 - y0) / 0.24)
        for k in range(m_):
            g.box((x0 + x1) / 2 + rs.uniform(-0.12, 0.12), y0 + (k + 0.5) * (y1 - y0) / m_, z + 0.01 + rs.gauss(0, 0.004), x1 - x0 + 0.5, 0.22, 0.04, rs.gauss(0, 0.008))
    g.flush()


def trestle(g, x, y, z=0.62, w=0.9, a=0.0):
    old = g.T
    g.T = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a, 4, "Z")
    g.beam((0, -w / 2, z), (0, w / 2, z), 0.09, 0.09)
    for s in (-1, 1):
        for q in (-1, 1):
            g.beam((0, s * (w / 2 - 0.1), z), (q * 0.24, s * (w / 2 - 0.02), 0), 0.05, 0.05)
    g.T = old


def ladder(x, y, z1, a=0.0, lean=0.45, mat="wood"):
    g = Geo("ladder", T[mat], bevel=0.004)
    d = Vector((-math.sin(a) * lean, math.cos(a) * lean, 0)); ux = Vector((math.cos(a), math.sin(a), 0))
    top = Vector((x, y, z1)); bot = top + d; bot.z = 0
    for s in (-0.2, 0.2):
        g.beam(bot + ux * s, top + ux * s + (top - bot) * 0.08, 0.04, 0.07)
    n = int(z1 / 0.29)
    for k in range(1, n + 1):
        p = bot.lerp(top, k / n); g.cyl(p - ux * 0.2, p + ux * 0.2, 0.017, n=7)
    g.flush()


def old_wheelset(x, y, a, tipped=False, fresh=False):
    g = Geo("wset", T["steel_old"] if fresh else T["crust"], sharp=40)
    R = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a, 4, "Z")
    if tipped:
        R = R @ Matrix.Translation((0, 0, 0.72)) @ Matrix.Rotation(1.15, 4, "X") @ Matrix.Translation((0, 0, -RD))
    g.T = R
    bm = T["scraped"] if fresh else T["crust"]; ty = T["steel"] if fresh else T["crust"]
    for s in (-1, 1):
        stock.spoked_wheel(g, (0, s * 0.75, RD), RD, 14, s, 0.135, (ty, bm), crank=(CR, 0.6 if s > 0 else 2.2), cw=1.2, ang=0.6)
    g.use(ty).cyl((0, -0.95, RD), (0, 0.95, RD), 0.085, n=16)
    g.flush()


def rod_loose(g, p0, p1, mat, bent=0.0):
    p0, p1 = Vector(p0), Vector(p1); n = 8
    pts = [p0.lerp(p1, k / n) + Vector((0, bent * math.sin(PI * k / n), 0)) for k in range(n + 1)]
    g.use(mat)
    for a, b_ in zip(pts[:-1], pts[1:]):
        g.beam(a, b_, 0.11, 0.045)
    for p in (p0, p1):
        g.cyl(p - Vector((0, 0, 0.05)), p + Vector((0, 0, 0.05)), 0.12, n=18)


def props(S):
    """Dünya koordinatı (m). Tren önü çalışma şeridi: y 6.7..8.0; yol y>=8.2 boş kalır."""
    ty = camp.T1; rs = random.Random(500 + S); K = camp.KIT
    M = T
    g = Geo("pr", M["wood_dk"], bevel=0.008, seg=1)
    # ---- eski dingiller: önce dağınık, 2'de temizlenmiş sırada, 3'te takılı
    if S < 2:
        old_wheelset(11.9, 6.9, 0.5, tipped=True); old_wheelset(13.4, 5.3, 0.05); old_wheelset(-1.6, 7.8, 1.2, tipped=True)
    elif S == 2:
        for k in range(4):
            g2 = 11.6 + k * 1.5; o = Geo("ws", M["steel_old"], sharp=40)
            o.T = Matrix.Translation((g2, ty, RZ))
            for s in (-1, 1):
                stock.spoked_wheel(o, (0, s * 0.75, RD), RD, 14, s, 0.135, (M["steel"], M["scraped"]), crank=(CR, 0.6 + k + (0 if s > 0 else 1.57)), cw=1.2, ang=0.6 + k)
            o.use(M["steel"]).cyl((0, -0.95, RD), (0, 0.95, RD), 0.085, n=16); o.flush()
    # ---- eğri biyeller yerde (0..9)
    if S < 9:
        rod_loose(g, (6.0, 7.35, 0.09), (8.9, 7.75, 0.1), M["crust"] if S < 1 else M["scraped"], 0.2); rod_loose(g, (4.3, 7.75, 0.08), (6.2, 7.5, 0.08), M["crust"] if S < 1 else M["scraped"], -0.12)
    if S < 8:      # kırık baca yerde
        g.use(M["crust"] if S < 1 else M["scraped"]).lathe((10.9, 7.6, 0.24), (0.9, 0.4, 0.0), [(0, 0.19), (0.02, 0.23), (0.4, 0.22), (0.42, 0.26), (0.5, 0.265), (0.5, 0.2)], 26, close=False)
    if S < 9:      # silindir kapağı
        g.use(M["crust"] if S < 1 else M["scraped"]).lathe((9.5, 6.95, 0.06), (0.1, 0.15, 1), [(0, 0.33), (0.03, 0.325), (0.05, 0.22), (0.09, 0.2), (0.1, 0.001)], 28)
    if S == 0:
        # moloz: gövdenin çevresi ve üstü; çökmüş sundurma makası
        K.rubble_pile(5.6, 6.95, 1.5, 0.75, 101, n=95, squash=(1.5, 0.75), planks=6, rebar=6); K.rubble_pile(1.0, 6.9, 1.1, 0.6, 102, n=60, squash=(1.3, 0.8))
        K.rubble_pile(9.4, 6.4, 1.2, 0.85, 103, n=70, squash=(1.0, 0.9)); K.rubble_pile(-2.6, 6.85, 1.1, 0.5, 104, n=50, squash=(1.4, 0.7)); K.rubble_pile(4.5, 3.6, 1.3, 1.1, 105, n=50, squash=(2.2, 0.7))
        zt = 2.84; tb = ty - 0.22
        for k in range(38):       # gövde üstünde kalan taş ve tuğlalar
            x = rs.uniform(2.4, 9.0); y = tb + rs.uniform(-0.34, 0.4); s_ = rs.uniform(0.09, 0.32)
            K.chunk(x, y, zt - 1.0 * (y - tb) ** 2 + 0.02, s_, s_ * 0.7, s_ * 0.45, rs.choice(K.chunk_mats), rs, props_coll)
        for k in range(16):
            x = rs.uniform(-3.8, -0.9); K.chunk(x, ty + rs.uniform(-0.8, 0.8), 2.35, rs.uniform(0.12, 0.4), rs.uniform(0.12, 0.3), 0.16, rs.choice(K.chunk_mats), rs, props_coll)
        g.use(M["rust_dk"])
        a, b_ = Vector((3.0, ty - 1.5, 3.25)), Vector((8.6, ty + 1.75, 0.55))
        for q in (0.0, 0.36):
            o = Vector((0.12 * q, -0.4 * q, q)); g.beam(a + o, b_ + o, 0.07, 0.07)
        for k in range(12):
            p = a.lerp(b_, k / 12); r = a.lerp(b_, (k + 1) / 12); o = Vector((0.043, -0.144, 0.36)); g.beam(p, p + o, 0.03, 0.03); g.beam(p, r + o, 0.028, 0.028)
        s2 = Geo("fallen_sheet", camp.MAT["corr_b"], sharp=60); corr_sheet(s2, (4.6, ty - 0.55, 2.62), (1, 0.12, -0.1), (0.1, 1, -0.75), 1.3, 1.6, bend=-0.35, rs=rs, torn=0.5); corr_sheet(s2.use(camp.MAT["corr_a"]), (-0.6, ty + 0.9, 1.7), (1, 0.05, 0.1), (0, 1, -0.95), 1.1, 1.7, bend=0.2, rs=rs, torn=0.4); s2.flush(solid=0.003)
        g.use(M["wood_dk"]); g.beam((1.6, 8.0, 0.1), (3.6, 5.9, 2.0), 0.16, 0.18); g.beam((7.0, 7.7, 0.1), (8.2, 6.2, 1.5), 0.14, 0.16)
        for k in range(26):      # gövdeyi sarmış ot
            K.tuft(rs.uniform(-5, 10), ty + rs.choice((1.6, 1.9, 2.2)) + rs.gauss(0, 0.15), 0.1, 1.1)
    if S == 1:
        K.rubble_pile(-1.9, 7.55, 0.95, 0.5, 111, n=55, squash=(1.4, 0.75)); K.rubble_pile(9.9, 7.6, 0.8, 0.4, 112, n=40)
        for (n, x, y, z, a, t) in (("picke_dirty_01", 3.4, 7.05, 0.3, 0.4, (0.35, 0.1)), ("rusted_spade_01", 4.1, 7.0, 0.42, 0.9, (0.3, 0.0)), ("sledgehammer_01", 5.2, 7.5, 0.06, 0.9, (PI / 2, 0))):
            model(n, x, y, z, a, 1.05, tilt=t)
        g.use(M["crust"])      # sökülen pas kabuğu ve sac parçaları
        for k in range(26):
            g.box(rs.uniform(0.5, 9.0), 6.75 + abs(rs.gauss(0, 0.3)), 0.06 + rs.uniform(0, 0.06), rs.uniform(0.15, 0.6), rs.uniform(0.1, 0.35), 0.008, Euler((rs.uniform(-0.4, 0.4), rs.uniform(-0.4, 0.4), rs.uniform(0, 6))).to_matrix())
        model("wooden_bucket_01", 2.6, 7.2, 0.0, 0.0); model("Lantern_01", 2.9, 7.1, 0.0, 0.0)
    if S in (2, 3):         # krikolar ve takozlar
        for x in ((1.0, 5.65, 8.9) if S == 2 else (0.4, 9.65)):
            for s in (-1, 1):
                cribbing(g.use(M["wood_dk"] if s > 0 else M["plank"]), x, ty + s * 1.02, 0.1, RZ + (0.93 if S == 2 else 0.86), rs)
        for x in ((2.6, 7.4) if S == 2 else (8.55,)):
            jack(g, x, ty + 1.05, 0.12, RZ + (0.8 if S == 2 else 0.82))
        cribbing(g.use(M["wood_dk"]), -1.0, 7.35, 0.0, 0.32, rs); g.use(M["steel_old"]).cyl((1.8, 7.3, 0.04), (3.7, 7.6, 0.06), 0.02, n=8)
        model("adjustable_wrench", 3.2, 7.2, 0.03, 0.4, 1.5, tilt=(PI / 2, 0)); model("small_oil_can_01", 2.2, 7.25, 0.0, 0.4, 1.4)
        if S == 3:
            for k in range(4):
                g.use(M["steel_old"]).box(4.6 + k * 0.34, 7.3 + 0.05 * (k % 2), 0.13, 0.24, 0.2, 0.26, rs.gauss(0, 0.2))
            jack(g, 6.2, 7.35, 0.0, 0.5)
    if S == 4:
        model("portable_welding_cart", 6.6, 7.35, 0.0, 2.7, 1.0)
        g.use(M["cable"]).tube([(6.4, 7.3, 0.5), (6.0, 7.2, 0.05), (5.4, 7.5, 0.04), (5.1, 7.0, 0.04), (5.5, 6.6, 0.3)], 0.013, 6)
        g.use(M["steel_old"])
        for k in range(4):
            g.box(4.0 + k * 0.05, 7.4, 0.02 + k * 0.016, 0.9, 0.55, 0.012, rs.gauss(0, 0.1))
        FXP.append({"kind": "weld", "p": [5.6, ty + 0.72, RZ + 0.95], "s": 1.0, "step": 4})
    if S in (4, 5):        # sehpada borular
        for x in (7.6, 9.6):
            trestle(g.use(M["wood"]), x + (0.2 if S == 4 else 0), 7.55)
        for k in range(22 if S == 5 else 30):
            r = k // 9; q = k % 9
            g.use(M["copper"] if k % 5 == 0 else M["steel"]).cyl((7.0 + rs.uniform(-0.1, 0.1), 7.22 + q * 0.075 + 0.037 * (r % 2), 0.71 + r * 0.066), (10.6 + rs.uniform(-0.1, 0.1), 7.22 + q * 0.075 + 0.037 * (r % 2), 0.71 + r * 0.066), 0.034, n=10)
    if S == 5:             # çürük borular yerde
        for k in range(26):
            y = 7.25 + rs.gauss(0, 0.22); g.use(M["rust"]).cyl((2.2 + rs.uniform(-0.3, 0.3), y, 0.05 + rs.uniform(0, 0.18)), (5.4 + rs.uniform(-0.3, 0.3), y + rs.gauss(0, 0.14), 0.05 + rs.uniform(0, 0.18)), 0.03, n=8)
        ladder(10.05, ty + 0.3, 2.3, a=-PI / 2, lean=0.75)
    if S in (6, 12):
        scaffold(4.3, 7.75, ty + 1.62, ty + 2.55, [1.45], rs)
        if S == 6:
            camp.barrel(3.5, 7.45, 0.0, "rust_dk", fire=True); FXP[-1]["step"] = 6; FXP[-1]["s"] = 0.4
            g.use(M["steel"])
            for k in range(5):
                g.box(8.6 + rs.gauss(0, 0.03), 7.3, 0.03 + k * 0.018, 0.75, 0.55, 0.014, rs.gauss(0, 0.12))
            model("cross_pein_hammer", 5.2, ty + 2.1, 1.5, 0.4, 1.3, tilt=(PI / 2, 0)); model("metal_toolbox", 7.2, ty + 2.2, 1.48, 0.1, 1.0)
        else:
            for k in range(3):
                g.use(M["black"]).lathe((4.7 + k * 0.42, ty + 2.2, 1.48), (0, 0, 1), [(0, 0.1), (0.2, 0.1)], 16)
    if S in (6, 7):        # ateş tuğlası paleti
        camp.pallet(g.use(M["wood_dk"]), 2.3, 7.35, 0.0, 0.05)
        for k in range(60 if S == 6 else 26):
            lay, q = k // 20, k % 20
            g.use(M["brick_f"]).box(1.83 + (q % 5) * 0.235, 7.02 + (q // 5) * 0.2, 0.17 + lay * 0.1, 0.225, 0.11, 0.095, rs.gauss(0, 0.02))
    if S == 7:
        camp.mound(3.9, 7.45, 0.42, 0.16, camp.MAT["sand"], 3, rough=0.5); model("cement_bag", 1.0, 7.4, 0.0, 0.3); model("cement_bag", 1.02, 7.42, 0.17, 0.5); model("wooden_bucket_02", 4.5, 7.25, 0.0, 0.0)
        model("rusted_spade_01", 3.8, 7.35, 0.4, 0.6, 1.0, tilt=(0.3, 0.1))
        g.use(M["wood"]).box(3.35, 6.9, 0.42, 1.3, 0.35, 0.05); g.box(2.8, 6.9, 0.2, 0.06, 0.3, 0.4); g.box(3.9, 6.9, 0.2, 0.06, 0.3, 0.4)
        # sonraki iş: yeni baca hazır
        g.use(M["gprimer"]).lathe((9.3, 7.5, 0.0), (0, 0, 1), [(0, 0.36), (0.05, 0.3), (0.11, 0.245), (0.5, 0.215), (0.56, 0.262), (0.63, 0.235)], 32)
    if S == 8:
        ladder(8.75, ty + 0.98, 2.9, a=0.0, lean=0.95)
        for a_ in (0.7, 2.75, 4.9):       # üç ayak vinç bacanın üstünde
            g.use(M["wood_dk"]).cyl((8.75 + math.cos(a_) * 2.05, ty + math.sin(a_) * 2.3, 0), (8.75, ty, 5.35), 0.06, 0.05, n=9)
        g.use(M["yellow"] if "yellow" in M else camp.MAT["yellow"]).box(8.75, ty, 5.0, 0.2, 0.15, 0.28); g.use(M["steel_old"]).tube([(8.75, ty, 4.9), (8.75, ty, 4.35)], 0.012, 5)
        for k in range(3):
            g.use(M["soot"]).lathe((7.4 + k * 0.32, 7.3 + 0.1 * (k % 2), 0), (0, 0, 1), [(0, 0.12), (0.22, 0.12), (0.22, 0.1)], 16)
    if S == 9:
        # A-sehpa ve caraskal; segmanlar; sehpada düzeltilen biyel
        for q in (7.55, 9.0):
            for s in (-1, 1):
                g.use(M["wood_dk"]).beam((q, 7.35 + s * 0.6, 0), (q, 7.35, 2.35), 0.09, 0.09)
        g.beam((7.35, 7.35, 2.38), (9.2, 7.35, 2.38), 0.1, 0.12); g.use(camp.MAT["yellow"]).box(8.3, 7.35, 2.15, 0.16, 0.12, 0.24); g.use(M["steel_old"]).tube([(8.3, 7.35, 2.05), (8.3, 7.35, 1.15)], 0.012, 5)
        g.use(M["steel"]).lathe((8.12, 7.35, 0.95), (1, 0, 0), [(0, 0.24), (0.05, 0.245), (0.06, 0.225), (0.09, 0.225), (0.1, 0.245), (0.15, 0.245), (0.16, 0.225), (0.2, 0.24)], 28); g.cyl((7.4, 7.35, 0.95), (8.12, 7.35, 0.95), 0.036, n=12)
        for x in (3.3, 5.6):
            trestle(g.use(M["wood"]), x, 7.35)
        rod_loose(g, (2.9, 7.2, 0.73), (6.1, 7.2, 0.73), M["steel"], 0.0); rod_loose(g, (3.1, 7.5, 0.73), (5.0, 7.5, 0.73), M["steel"], 0.0)
        for k in range(4):
            g.use(M["steel"]).lathe((6.7 + k * 0.1, 7.6, 0.01 + k * 0.022), (0, 0, 1), [(0, 0.25), (0.02, 0.25), (0.02, 0.22), (0, 0.22), (0, 0.25)], 28, close=False)
    if S == 10:
        for x in (3.3, 5.0):
            trestle(g.use(M["wood"]), x, 7.35)
        g.use(M["plank"]).box(4.15, 7.35, 0.69, 2.3, 0.5, 0.04); model("metal_toolbox", 3.6, 7.35, 0.71, 0.1); model("adjustable_wrench", 4.3, 7.3, 0.72, 0.5, 1.5, tilt=(PI / 2, 0)); model("small_oil_can_01", 4.75, 7.42, 0.71, 0.5, 1.4)
        model("oil_tin", 5.0, 7.3, 0.71, 0.5, 1.3); model("wooden_crate_01", 6.4, 7.3, 0.0, 0.3)
        for k in range(5):      # bekleyen fren pabuçları
            g.use(M["steel_old"]).box(7.3 + k * 0.2, 7.35, 0.09, 0.1, 0.42, 0.16, rs.gauss(0, 0.12))
    if S == 11:
        model("tool_cart", 6.2, 7.35, 0.0, 0.1, 0.9)
        g.use(M["cable"])
        g.tube([(8.7 + math.cos(k * 0.5) * 0.36, 7.4 + math.sin(k * 0.5) * 0.3, 0.05 + 0.004 * k) for k in range(38)], 0.026, 7)
        for k in range(3):
            g.use(M["red"]).lathe((9.6 + k * 0.3, 7.35, 0), (0, 0, 1), [(0, 0.11), (0.2, 0.11), (0.2, 0.095)], 16)
        g.use(M["steel_old"]).box(3.4, 7.4, 0.09, 0.42, 0.12, 0.16, 0.3); g.box(3.8, 7.3, 0.09, 0.42, 0.12, 0.16, -0.5)
    if S == 12:
        camp.mound(2.2, 7.55, 0.7, 0.34, camp.MAT["sand"], 9, rough=0.3); model("rusted_spade_01", 2.4, 7.4, 0.45, 0.3, 1.0, tilt=(0.3, 0.1)); model("wooden_bucket_01", 3.2, 7.3, 0.0, 0.0); model("metal_jerrycan", 3.55, 7.45, 0.0, 0.3)
        g.use(M["wood"])
        for (cx, cy, sx, sy) in ((1.0, 7.3, 0.9, 0.05), (1.0, 7.75, 0.9, 0.05), (0.57, 7.52, 0.05, 0.45), (1.43, 7.52, 0.05, 0.45)):
            g.box(cx, cy, 0.5, sx, sy, 0.1)
        for q in range(9):
            g.use(M["steel_old"]).cyl((0.6 + q * 0.1, 7.3, 0.47), (0.6 + q * 0.1, 7.75, 0.47), 0.004, n=4)
        for (x, y) in ((0.6, 7.3), (1.4, 7.3), (0.6, 7.75), (1.4, 7.75)):
            g.use(M["wood"]).box(x, y, 0.24, 0.05, 0.05, 0.48)
    if S == 13:
        ladder(1.3, ty + 1.5, 3.2, a=0.0, lean=1.0)
        for x in (3.4, 5.1):
            trestle(g.use(M["wood"]), x, 7.4)
        for k in range(3):
            g.use(M["steel"] if k % 2 else M["primer"]).box(4.2 + rs.gauss(0, 0.05), 7.4, 0.685 + k * 0.012, 2.1, 0.95, 0.009, rs.gauss(0, 0.05))
        for k in range(3):
            g.use(M["primer"]).lathe((2.5 + k * 0.27, 7.2 + 0.1 * (k % 2), 0), (0, 0, 1), [(0, 0.1), (0.2, 0.1), (0.2, 0.09)], 16)
        model("portable_welding_cart", 0.0, 7.45, 0.0, 2.4, 1.0)
        for k in range(8):
            g.use(M["steel"]).box(3.0 + rs.uniform(0, 3), 7.9 + rs.uniform(-0.2, 0.1), 0.03, rs.uniform(0.1, 0.4), rs.uniform(0.05, 0.2), 0.008, rs.uniform(0, 6))
    if S == 14:
        camp.crate(g.use(M["wood"]), 4.2, 7.35, 0.0, 0.9, 0.6, 0.5, 0.05, rs)
        for k, (x, y) in enumerate(((3.95, 7.25), (4.25, 7.3), (4.45, 7.45))):
            g.use(M["brass"]).lathe((x, y, 0.53), (0.1, 0.3, 1), [(0, 0.09), (0.04, 0.09), (0.045, 0.08)], 20); g.use(M["glass_g"]).lathe((x + 0.005, y + 0.013, 0.575), (0.1, 0.3, 1), [(0, 0.078), (0.002, 0.001)], 20, close=False)
        g.use(M["copper"]).tube([(5.4 + math.cos(k * 0.5) * 0.3, 7.4 + math.sin(k * 0.5) * 0.28, 0.03 + 0.003 * k) for k in range(30)], 0.012, 6)
        ladder(3.1, ty + 1.42, 2.5, a=0.0, lean=0.8); model("metal_toolbox", 6.0, 7.3, 0.0, 0.3)
        g.use(M["black"])
        for k in range(3):
            g.lathe((1.6 + k * 0.28, 7.25, 0), (0, 0, 1), [(0, 0.11), (0.2, 0.11), (0.2, 0.095)], 16)
    if S == 15:
        scaffold(-5.4, -2.9, ty + 1.62, ty + 2.5, [1.0], rs)
        g.use(M["steel"])
        for k in range(4):
            g.box(-1.6 + rs.gauss(0, 0.03), 7.35, 0.02 + k * 0.014, 1.0, 0.8, 0.01, rs.gauss(0, 0.12))
        model("portable_welding_cart", -0.4, 7.4, 0.0, 2.6, 1.0); model("cross_pein_hammer", -4.2, ty + 2.0, 1.05, 0.4, 1.3, tilt=(PI / 2, 0))
        FXP.append({"kind": "weld", "p": [-4.0, ty + 1.45, RZ + 2.3], "s": 0.8, "step": 15})
    if S in (15, 16):
        camp.mound(-7.4, 6.4, 1.1 if S == 15 else 0.8, 0.62 if S == 15 else 0.36, M["coal"], 5, squash=(1.1, 0.85), rough=0.8, n=130, chunk=camp.lumps(M["coal"], 0.1, 0.22))
    if S == 16:           # rampa ve el arabası, su hortumu
        for k in range(3):
            g.use(M["plank"]).beam((-2.0 + k * 0.25, 8.0, 0.05), (-2.0 + k * 0.25, ty + 1.45, RZ + 2.5), 0.23, 0.045)
        g.use(M["wood_dk"]).beam((-2.0, 7.0, 0), (-2.0, 7.0, 1.75), 0.08, 0.08); g.beam((-1.5, 7.0, 0), (-1.5, 7.0, 1.75), 0.08, 0.08)
        for k in range(4):      # kömür sepetleri
            x, y = -4.9 + k * 0.55, 7.35 + 0.12 * (k % 2)
            g.use(M["wood"]).lathe((x, y, 0), (0, 0, 1), [(0, 0.17), (0.3, 0.24), (0.32, 0.25), (0.32, 0.22)], 16, close=False); g.use(M["coal"]).ball((x, y, 0.26), 0.22, 10, 6, sq=(1, 1, 0.45))
        g.use(M["cable"]).tube([(-5.35, ty + 0.3, RZ + 2.75), (-5.5, ty + 1.5, RZ + 2.85), (-5.7, ty + 1.75, 1.6), (-6.0, 7.6, 0.06), (-7.2, 8.0, 0.05), (-8.6, 8.1, 0.05)], 0.035, 8)
        camp.barrel(-8.9, 7.7, 0.0, "blue", lid=False)
    if S == 17:
        for a_ in (0.6, 2.6, 4.6):
            g.use(M["wood_dk"]).cyl((11.7 + math.cos(a_) * 1.35, ty + 0.3 + math.sin(a_) * 1.6, 0), (11.7, ty + 0.3, 3.4), 0.055, 0.045, n=9)
        g.use(camp.MAT["yellow"]).box(11.7, ty + 0.3, 3.1, 0.18, 0.14, 0.26); g.use(M["steel_old"]).tube([(11.7, ty + 0.3, 3.0), (11.55, ty + 0.2, 2.2), (11.1, ty, 1.72)], 0.012, 5)
        model("portable_welding_cart", 9.3, 7.4, 0.0, 2.4, 1.0)
        g.use(M["armor3"])
        for k in range(4):
            g.box(7.6 + rs.gauss(0, 0.04), 7.4, 0.03 + k * 0.025, 1.2, 0.75, 0.02, rs.gauss(0, 0.1))
        FXP.append({"kind": "weld", "p": [10.35, ty + 1.3, RZ + 0.75], "s": 0.8, "step": 17})
    if S == 18:
        g.use(M["armor"])
        for k in range(5):       # dayalı levhalar
            g.box(4.9 + k * 0.1, 7.15 + k * 0.035, 0.42, 1.0, 0.02, 0.85, Euler((0.32, 0, rs.gauss(0, 0.03))).to_matrix()); g.use(M[("armor2", "armor3", "armor")[k % 3]])
        model("portable_welding_cart", 6.7, 7.45, 0.0, 2.7, 1.0); trestle(g.use(M["wood"]), 2.4, 7.4); trestle(g, 3.6, 7.4); g.use(M["armor2"]).box(3.0, 7.4, 0.69, 1.7, 0.8, 0.022, 0.04)
        FXP.append({"kind": "weld", "p": [6.3, ty + 1.4, RZ + 2.2], "s": 0.9, "step": 18})
    if S == 19:
        camp.spool(6.9, 7.4, 0.42, 0.42, 0.15); g.use(M["cable"]).tube([(6.9, 7.2, 0.7), (7.6, 7.0, 0.05), (8.6, 7.1, 0.04), (9.0, 6.75, 0.5), (9.1, 6.45, 1.7)], 0.013, 6)
        model("portable_generator", 8.2, 7.6, 0.0, 0.1, 1.0); ladder(9.0, ty + 0.98, 2.9, a=0.0, lean=0.95); model("metal_toolbox", 5.6, 7.3, 0.0, 0.2)
        trestle(g.use(M["wood"]), 2.6, 7.4); g.use(M["armor3"]).box(2.6, 7.4, 0.69, 0.6, 0.75, 0.02, 0.2)
    if S in (19, 20):      # tarete gidecek kum torbaları
        bg = Geo("bags_wait", M["sand"], sharp=70); r3 = random.Random(3)
        for k in range(18 if S == 19 else 7):
            sandbag(bg, -4.4 + (k % 5) * 0.6 + r3.gauss(0, 0.03), 7.25 + 0.3 * ((k // 5) % 2), 0.02 + (k // 10) * 0.15, r3.gauss(0, 0.12), r3)
        bg.flush()
    if S == 20:
        ladder(-5.3, ty + 1.45, 2.8, a=0.0, lean=0.85); model("ammo_box", -2.6, 7.3, 0.0, 0.3); model("ammo_box", -2.3, 7.4, 0.0, 1.2); model("wooden_military_crate", -1.5, 7.4, 0.0, 0.1, 0.9)
        for a_ in (-0.35, 0.35):
            g.use(M["wood_dk"]).beam((-3.2, ty + 1.9 + 0.0, 0), (-3.2 + a_, ty + 1.7, 0.02), 0.06, 0.06)
    if S == 21:
        g.use(M["steel_old"]).cyl((-6.9, 7.2, 0.04), (-5.3, 7.4, 0.05), 0.022, n=8); model("Lantern_01", -5.0, 7.15, 0.0, 0.0); model("metal_toolbox", -4.2, 7.3, 0.0, 0.3)
        g.use(M["rope"]).tube([(-3.2 + math.cos(k * 0.5) * 0.28, 7.4 + math.sin(k * 0.5) * 0.26, 0.03 + 0.004 * k) for k in range(34)], 0.02, 6)
        cribbing(g.use(M["wood_dk"]), -7.9, 7.4, 0.0, 0.16, rs, 0.6)
    if S == 22:
        ladder(-9.4, ty + 1.5, 2.9, a=0.0, lean=0.9)
        for k in range(4):
            g.use(M[("armor2", "armor3", "armor")[k % 3]]).box(-7.6 + k * 0.08, 7.2 + k * 0.035, 0.36, 0.95, 0.02, 0.72, Euler((0.3, 0, rs.gauss(0, 0.03))).to_matrix())
        model("portable_welding_cart", -6.2, 7.45, 0.0, 2.6, 1.0)
        FXP.append({"kind": "weld", "p": [-8.6, ty + 1.45, RZ + 2.0], "s": 0.9, "step": 22})
    if S in (22, 23):       # yüklenecek erzak
        n = 1.0 if S == 22 else 0.45
        for k, (x, y, sx, sy, sz, z, m_) in enumerate(((-4.4, 7.4, 0.8, 0.6, 0.5, 0.12, "wood"), (-3.55, 7.35, 0.65, 0.6, 0.42, 0.12, "wood_new"), (-4.3, 7.4, 0.6, 0.5, 0.4, 0.66, "plank"), (-2.6, 7.4, 0.8, 0.6, 0.5, 0.12, "wood"), (-2.5, 7.4, 0.6, 0.5, 0.4, 0.66, "wood"))):
            if k / 5 < n:
                camp.crate(g.use(M[m_]), x, y, z, sx, sy, sz, rs.gauss(0, 0.08), rs)
        camp.pallet(g.use(M["wood_dk"]), -4.0, 7.4, 0.0, 0.02, 1.8); camp.pallet(g, -2.5, 7.4, 0.0, 0.05)
        for k in range(int(6 * n)):
            model(("metal_jerrycan_green", "plastic_jerrycan", "metal_jerrycan")[k % 3], -1.6 + k * 0.28, 7.35 + 0.12 * (k % 2), 0.0, rs.uniform(-0.4, 0.4), 1.0)
        for k in range(int(7 * n)):
            model("cement_bag", 0.7 + (k % 3) * 0.62, 7.4, (k // 3) * 0.17, rs.gauss(0, 0.1), 1.0)
    if S == 23:
        model("ammo_box", 2.6, 7.3, 0.0, 0.2); model("ammo_box", 2.95, 7.35, 0.0, 0.9); ladder(-8.0, ty + 1.5, 3.0, a=0.0, lean=0.9)
    if S == 24:
        model("Lantern_01", 1.0, 6.95, 0.0, 0.0); model("Lantern_01", -3.0, 6.95, 0.0, 0.0); model("small_oil_can_01", 5.2, 7.0, 0.0, 0.3, 1.5)
    g.flush()


# ------------------------------------------------------------------ duruş (gövdenin konumu/eğimi) ve kurulum
def pose(S):
    """Lokomotif gövdesi: (dx, dy, dz, yana yatma, yunuslama, yaw); tender aynısı."""
    if S == 0:
        return (0.0, 0.18, -0.52, 0.15, 0.022, 0.03), (-0.35, 0.1, -0.24, -0.1, -0.03, -0.045)
    if S == 1:
        return (0.0, 0.18, -0.52, 0.15, 0.022, 0.03), (-0.35, 0.1, -0.24, -0.1, -0.03, -0.045)
    if S == 2:
        return (0.0, 0.0, 0.27, 0.015, -0.006, 0.0), (-0.35, 0.1, -0.24, -0.1, -0.03, -0.045)
    if S == 3:
        return (0.0, 0.0, 0.05, 0.0, 0.0, 0.0), (-0.3, 0.05, -0.1, -0.05, -0.015, -0.02)
    return (0, 0, 0, 0, 0, 0), (0, 0, 0, 0, 0, 0)


def extras24(B, TN):
    """Son gün: bayrak, isim levhası, tebeşir yazıları."""
    g = Geo("flag_pole", T["steel_old"], parent=B); g.cyl((10.0, 1.2, 1.4), (10.0, 1.24, 2.55), 0.013, n=6); g.cyl((10.0, -1.2, 1.4), (10.0, -1.24, 2.55), 0.013, n=6); g.flush()
    g = Geo("flags", camp.MAT["blanket_r"], parent=B, sharp=80)
    for y in (1.24, -1.24):
        g.grid(lambda u, v, y=y: Vector((10.0 - 0.5 * u, y + 0.05 * math.sin(u * 7 + v), 2.53 - 0.34 * v - 0.07 * u + 0.02 * math.sin(u * 9))), 12, 8)
    g.flush(solid=0.004)


def build(step, camp_mod=None, with_props=True):
    global STEP
    STEP = step
    tmats()
    ty = camp.T1
    (dx, dy, dz, rx, ry, rz), (tx, ty_, tz, trx, try_, trz) = pose(step)
    root = anchor("train_root", 0, ty, RZ)
    # gövde çapası: eğilme kameradan öteye (üst yanı -y'ye)
    B = anchor("loco_body", dx, dy, dz, rz=rz, rx=rx, ry=ry, parent=root)
    W = anchor("loco_wheels", 0, 0, 0.0 if step > 3 else 0.0, parent=root)
    TN = anchor("tender", tx, ty_, tz, rz=trz, rx=trx, ry=try_, parent=root)
    boiler(B); smokebox(B); frame_running(B); cylinders(B); rods(B); wheels(W); brakes(B); cab(B); lamps_front(B); plough(B); armour(B); searchlight(B)
    tender(TN); wagons(root)
    if step >= 24:
        extras24(B, TN)
    if step >= 16:
        FXP.append({"kind": "chimney", "p": [8.75, ty, RZ + ZB + RB + 0.62], "s": 0.7 if step < 24 else 1.15, "step": step})
    if step >= 24:
        FXP.append({"kind": "steam", "p": [8.7, ty + 1.15, RZ + 0.5], "s": 1.0, "step": step}); FXP.append({"kind": "steam", "p": [3.7, ty, RZ + ZB + 1.22], "s": 0.7, "step": step})
    if with_props:
        prop(props, step)
    return root


def work(k):
    """k. adımda tren başındaki iş durakları (metre): (x, y, baktığı x, y, iş[, z])."""
    ty = camp.T1; f = 7.0
    W = {
        0: [(4.0, 8.35, 5.0, 6.9, "hammer"), (0.4, 8.0, 1.0, 6.9, "hammer"), (8.2, 8.5, 9.2, 6.6, "carry")],
        1: [(2.9, 7.6, 3.2, 6.2, "hammer"), (6.6, 7.4, 6.6, 5.8, "hammer"), (0.2, 7.5, 0.4, 6.2, "carry")],
        2: [(3.4, 7.05, 2.6, 6.3, "wrench"), (8.4, 7.1, 7.4, 6.3, "wrench"), (12.6, 7.0, 12.8, 5.9, "hammer")],
        3: [(3.4, 7.0, 3.4, 5.8, "hammer"), (8.0, 7.05, 8.4, 6.2, "wrench"), (5.7, 6.95, 5.4, 5.8, "wrench")],
        4: [(5.55, 7.0, 5.55, 6.0, "weld"), (2.7, 7.0, 2.7, 5.9, "hammer"), (8.9, 7.1, 8.6, 6.0, "idle")],
        5: [(10.95, 5.75, 9.8, 5.35, "wrench"), (8.6, 8.35, 8.6, 7.5, "wrench"), (6.2, 7.0, 6.4, 5.9, "hammer")],
        6: [(5.4, ty + 2.05, 5.4, 5.6, "hammer", 1.5), (7.1, ty + 2.15, 7.0, 5.6, "wrench", 1.5), (3.5, 8.2, 3.5, 7.4, "wrench")],
        7: [(3.35, 7.35, 3.35, 6.0, "wrench"), (2.3, 8.25, 2.3, 7.4, "carry"), (5.6, 7.1, 5.7, 5.9, "hammer")],
        8: [(10.75, 5.8, 9.8, 5.35, "wrench"), (6.7, 7.05, 6.9, 6.0, "wrench"), (10.3, 7.8, 8.8, 6.0, "idle")],
        9: [(8.35, 8.0, 8.35, 7.3, "wrench"), (4.4, 8.15, 4.4, 7.3, "hammer"), (6.6, 6.95, 7.4, 6.2, "wrench")],
        10: [(3.2, 6.85, 3.3, 6.0, "wrench"), (6.0, 6.85, 6.4, 6.0, "wrench"), (4.2, 8.1, 4.2, 7.4, "hammer")],
        11: [(5.2, 6.95, 5.0, 6.0, "wrench"), (8.1, 6.95, 8.0, 6.3, "wrench"), (2.5, 6.95, 2.4, 6.0, "hammer")],
        12: [(5.3, ty + 2.05, 5.3, 5.6, "wrench", 1.5), (7.0, ty + 2.15, 6.9, 5.6, "wrench", 1.5), (2.2, 8.4, 2.2, 7.5, "carry")],
        13: [(0.2, 6.95, 0.8, 6.4, "weld"), (4.2, 8.2, 4.2, 7.4, "hammer"), (7.6, 7.1, 7.4, 6.2, "idle")],
        14: [(4.2, 8.05, 4.2, 7.3, "wrench"), (6.9, 6.95, 7.0, 6.2, "wrench"), (1.2, 6.95, 1.2, 6.2, "wrench")],
        15: [(-4.0, ty + 2.05, -4.0, 5.8, "weld", 1.05), (-1.6, 8.2, -1.6, 7.4, "hammer"), (5.0, 6.95, 5.0, 6.0, "wrench")],
        16: [(-1.75, 8.5, -3.0, 7.4, "carry"), (3.1, 7.0, 3.0, 6.1, "wrench"), (-6.0, 7.45, -7.2, 6.6, "hammer")],
        17: [(10.6, 7.55, 10.7, 6.6, "weld"), (8.0, 8.25, 7.8, 7.4, "hammer"), (5.0, 7.0, 5.0, 6.1, "wrench")],
        18: [(6.2, 7.0, 6.2, 6.4, "weld"), (3.0, 8.25, 3.0, 7.4, "hammer"), (0.8, 7.0, 0.9, 6.5, "hammer")],
        19: [(8.0, 6.95, 8.0, 6.4, "wrench"), (2.6, 8.2, 2.6, 7.4, "hammer"), (5.0, 7.0, 5.0, 6.4, "weld")],
        20: [(-3.6, 8.15, -3.4, 7.2, "carry"), (-1.6, 8.15, -1.6, 7.4, "wrench"), (4.0, 7.0, 4.0, 6.4, "wrench")],
        21: [(-6.3, 7.1, -6.5, 5.6, "wrench"), (-9.4, 7.2, -9.4, 6.0, "hammer"), (3.6, 7.0, 3.6, 6.4, "wrench")],
        22: [(-8.6, 7.05, -8.6, 6.0, "weld"), (-11.0, 7.1, -11.0, 6.0, "hammer"), (-3.2, 8.25, -4.0, 7.4, "carry")],
        23: [(-3.4, 8.3, -4.2, 7.4, "carry"), (-10.6, 7.2, -10.8, 6.0, "carry"), (2.2, 7.0, 2.2, 6.4, "wrench"), (0.9, 8.2, 1.1, 7.4, "carry")],
        24: [(3.2, 7.0, 3.2, 6.4, "wrench"), (7.6, 7.2, 8.0, 6.2, "idle"), (-3.0, 7.4, -3.0, 6.2, "talk"), (-9.6, 7.3, -9.6, 6.0, "idle")],
    }[k]
    return [dict({"p": [w[0], w[1]], "face": [w[2], w[3]], "role": w[4]}, **({"z": w[5]} if len(w) > 5 else {})) for w in W]
