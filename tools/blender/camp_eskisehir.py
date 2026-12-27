"""Eskişehir gündüz üssü: lokomotif fabrikasının avlusu. Trenle gelen kamp (vagon koğuş, çadır, sundurma, depo) burada
başka bir düzende kurulur; taş gar yerine kemerli tuğla salon, çamur yerine kuru bozkır toprağı, çit yerine fabrika duvarı,
öndeki kör hatlarda sıra sıra teker takımları. build_back.py --city eskisehir önce apply()'ı çağırır.
Tren tamdır; üç katman (0..2) yalnız çevresindeki işi değiştirir: kazan ve tekerler, savaş vagonunun yayları, kömür ve su."""
import math, random
import numpy as np
import bpy
from mathutils import Vector, Matrix, Euler
from common import *
from geo import *
import camp, train, stock, campkit as CK, stonekit as SK
import eskisehir as ES
from camp import MAT, anchor, model, _smooth, fbm, smooth_path, in_view
from ruinkit import wall_x, wall_y, raw_box

LAST = 2
STRAW = {}


def apply():
    """camp.py'nin yerleşim sabitlerini Eskişehir'inkiyle değiştirir."""
    C = camp
    C.T2, C.T2_X0, C.WALL_Y = -9.1, 1.6, -11.3
    C.LAY = {"kogus": {"x0": 3.4, "x1": 9.6, "y": -4.3, "h": 3.6}, "revir": {"x0": -4.4, "x1": 0.0, "y0": -8.9, "y1": -5.5, "h": 2.75},
             "atolye": {"x0": -11.4, "x1": -6.2, "y0": -5.6, "y1": -2.4, "h": 3.1}, "depo": {"x0": 8.4, "x1": 14.4, "y": C.T2, "h": 3.3},
             "silahhane": {"x0": -4.7, "x1": -2.26, "y0": 9.3, "y1": 12.3, "h": 2.6}}
    C.FIRE, C.WATER, C.RAIN, C.HOIST, C.LINE_DX = (-2.0, -2.2), (-15.3, -0.5), None, (-12.75, -3.7), 2.3
    C.PATHS = [
        ([(-24, 2.4), (-17.5, 1.9), (-13.0, 0.2), (-8.5, -0.6), (-4.6, -0.4), (-1.5, -0.3), (1.6, -1.0), (4.6, -1.7), (8.5, -1.8), (11.3, -1.4), (12.3, 2.0), (12.6, 5.3), (12.0, 8.2)], 1.5, 0.035),
        ([(12.0, 8.2), (8.0, 9.0), (3.0, 8.8), (-2.0, 8.5), (-6.0, 8.4), (-10.5, 8.2), (-16, 8.7), (-24, 9.6)], 1.4, 0.035),
        ([(-1.5, -0.3), (-0.2, -3.0), (-1.4, -5.2)], 1.0, 0.03),
        ([(1.6, -1.0), (1.7, -4.4), (2.0, -7.0), (5.6, -7.3), (9.8, -7.2), (13.2, -6.6), (12.4, -4.0), (11.3, -1.4)], 1.0, 0.03),
        ([(-5.6, 8.4), (-6.1, 10.6), (-5.4, 12.9), (-3.4, 13.3)], 1.0, 0.03),
        ([(-13.0, 0.2), (-13.9, 3.0), (-14.6, 8.5)], 1.0, 0.03),
        ([(4.0, 8.9), (4.6, 11.5), (4.4, 16)], 1.0, 0.03),
        ([(-5.0, -0.5), (-5.2, -3.4), (-5.6, -7.4), (-10.0, -7.6), (-15.0, -6.4)], 0.9, 0.025),
    ]
    C.PUDDLES = [(12.9, 0.6, 0.9, 0.5, 0.9), (-14.9, 1.4, 0.8, 0.45, 0.3), (6.8, 10.9, 0.9, 0.4, 0.2)]
    C.ASH = [(C.FIRE[0], C.FIRE[1], 1.5), (-11.6, -1.9, 1.0), (15.8, -4.0, 1.8), (9.6, 11.2, 1.0), (4.0, -9.6, 1.6)]
    C.OIL = [(3.0, 5.3, 2.6), (7.5, 5.3, 2.2), (-3.0, 5.3, 2.0), (-8.8, -3.0, 1.8), (0.5, 7.6, 1.0), (6.0, 7.9, 0.9), (-10.0, 10.2, 1.7), (-9.0, 12.2, 1.5), (-13.0, -3.0, 1.0), (3.8, -9.2, 1.3)]
    C.CAMP_POLES = [(-5.2, -6.6, 4.1), (1.9, -5.4, 3.8)]
    C.CAMP_RUNS = [((-5.2, -6.6, 4.05), (1.9, -5.4, 3.75), 0.5, 6), ((-5.2, -6.6, 4.05), (-6.2, -2.5, 3.1), 0.2, 2), ((1.9, -5.4, 3.75), (3.7, -4.4, 3.85), 0.12, 0)]
    C.GENERATOR = (-5.7, 9.6)
    C.YARDS = [(-2.0, -1.6, 6.0, 2.2), (3.5, 8.4, 8.0, 1.8), (8.0, -1.8, 4.5, 1.3)]
    C.STEPS_AT = [(420, 0.55, (-1.5, 4.0), (-1.6, 1.3)), (0, 0.45, (3.0, 5.0), (8.4, 0.8))]
    C.SPURS = [(9.9, -14.4, -6.6), (12.9, -14.0, -6.8)]
    C.GROUND = {"base": (1.20, 1.06, 0.90), "dirt": (1.12, 0.98, 0.82), "grass": (0.98, 0.90, 1.30), "grass_k": 0.42, "mud": (1.02, 0.86, 0.68), "ballast": (1.08, 1.02, 0.98), "wet": 0.18}
    C.LOOSE = False
    C.todo = todo; C.dress = dress; C.spots = spots
    train.build_full = train.build; train.build = build_train; train.work = work


# ------------------------------------------------------------------ malzeme
def mats():
    M = MAT
    if "coping" in M:
        return M
    ES.works_mats(M)
    M["tinp"] = M["corr_b"]
    M["crust"] = M["rust"]
    return M


# ------------------------------------------------------------------ fabrika salonu
GATE = (2.35, 5.35, 2.35)            # büyük kapı: x0, x1, omuz


def works(H):
    """Montaj salonunun cephesi: kemerli demir doğramalı pencereler, lokomotif kapısı, ucu çökmüş."""
    M = mats(); y = camp.WALL_Y; rs = random.Random(71); a, b, sh = GATE
    ops = [(-1.0, 0.75, 1.25, 2.75)] + [(6.3 + i * 2.45, 8.05 + i * 2.45, 1.25, 2.85) for i in range(8)]
    fld = ES.arch_fn(ops + [(a, b, -0.3, sh)], lambda u: 5.9 - 5.0 * np.exp(-np.clip(u + 3.0, 0, 99) / 1.5) - 1.5 * np.exp(-((u - 13.2) / 1.3) ** 2), 61)
    SK.contour_plate("works", fld, -3.2, 27.0, -0.1, 6.0, 0.032, 0.42, wall_x(y), M["brick"], None, 61, 0.03)
    for (p, q, z0, s) in ops:
        ES.arch_trim(M, p, q, z0, s, y, rs); ES.pane_frame(M, p + 0.02, q - 0.02, z0, s, y - 0.17, rs, rs.uniform(0.35, 0.8), 0.0)
    ES.arch_trim(M, a, b, 0.0, sh, y, rs, 0.12, False)
    raw_box(12.0, y - 2.6, -0.1, 31.0, 0.1, 6.4, M["dark"])
    g = Geo("wpil", M["brick"], bevel=0.012, seg=1)
    for x in [1.55] + [5.85 + i * 2.45 for i in range(9)]:
        zt = 5.1 if abs(x - 13.2) > 1.4 else 3.6
        g.use(M["brick"]).box(x, y + 0.07, zt / 2, 0.52, 0.18, zt); g.use(M["coping"]).box(x, y + 0.08, 0.16, 0.62, 0.24, 0.32); g.box(x, y + 0.09, zt + 0.03, 0.60, 0.24, 0.10)
    x = 1.4
    while x < 27.0:                       # kat silmesi: taş taş, kimi düşmüş
        w = rs.uniform(0.5, 0.85)
        if rs.random() < 0.88 and abs(x + w / 2 - 13.2) > 1.3:
            g.use(M["coping"]).box(x + w / 2, y + 0.06 + rs.gauss(0, 0.004), 4.34 + rs.gauss(0, 0.004), w - 0.012, 0.22, 0.13)
        x += w
    g.flush()
    # kapı: bir kanat duvara dayalı açık, öteki aralık; içeride lamba ve lokomotif burnu
    zt = sh + (b - a) / 2
    for (hx, ang, s) in ((a, 1.92, 1), (b, 0.42, -1)):
        e = anchor("gate", hx, y - 0.30, 0.02, rz=(-ang if s > 0 else ang) if s < 0 else ang)
        g = Geo("gleaf", M["wood_green"], bevel=0.006, seg=1, parent=e); W = (b - a) / 2 - 0.05; n = 8
        for i in range(n):
            xx = s * W * (i + 0.5) / n; top = sh + math.sqrt(max(0.0, ((b - a) / 2) ** 2 - ((b - a) / 2 - abs(xx)) ** 2)) - 0.06
            if rs.random() < 0.93:
                g.use(M[rs.choice(("wood_green", "wood_green", "plank"))]).box(xx, rs.gauss(0, 0.004), top / 2, W / n - 0.01, 0.045, top - 0.05)
        for z in (0.35, 1.45, 2.5):
            g.use(M["wood_dk"]).box(s * W / 2, 0.045, z, W, 0.05, 0.16)
        g.use(M["iron"])
        for z in (0.35, 2.5):
            g.box(s * W * 0.36, 0.078, z, W * 0.7, 0.012, 0.07)
        g.flush()
    raw_box((a + b) / 2, y - 1.3, -0.06, b - a, 2.6, 0.05, M["soil"], coll=ground_coll)
    camp.hang_lamp((a + b) / 2 + 0.2, y - 1.0, 3.0, 0.5, 210)
    ES.text("LOKOMOTİF", 9.95, y + 0.025, 4.72, 0.52, M["stencil"], "BlackOpsOne.ttf", squeeze=0.95)
    ES.text("FABRİKASI", 17.0, y + 0.025, 4.72, 0.52, M["stencil"], "BlackOpsOne.ttf", squeeze=0.95)
    # çöken uç: tuğla yığını, makas parçası
    CK.pile(-2.5, y + 0.55, 1.7, 1.0, 211, H(-2.5, y + 0.55) - 0.02, (1.3, 0.8), 5, 4); CK.pile(13.3, y + 0.55, 1.1, 0.5, 212, H(13.3, y + 0.5) - 0.02, (1.3, 0.7), 3, 2)
    g = Geo("wtruss", M["rust_dk"], bevel=0.0); p, q = Vector((-3.9, y + 1.3, 0.2)), Vector((-0.6, y - 0.1, 3.9)); up = Vector((-0.55, 0.05, 0.5)) * 0.55
    g.beam(p, q, 0.07, 0.07); g.beam(p + up, q + up, 0.07, 0.07)
    for k in range(9):
        t = p.lerp(q, k / 8); g.beam(t, t + up, 0.035, 0.035)
        if k < 8:
            g.beam(t, p.lerp(q, (k + 1) / 8) + up, 0.03, 0.03)
    g.flush()


def side_wall(H):
    """Soldaki fabrika duvarı: örülü tuğla, harpuşta, dökülmüş yerler; demir kapı aralığında hat geçer."""
    M = mats(); rs = random.Random(29); X = -17.3
    top = lambda u: 2.25 - 1.25 * np.exp(-((u + 3.4) / 0.9) ** 2) - 0.5 * np.exp(-((u + 8.6) / 0.6) ** 2)
    SK.contour_plate("swall", ES.arch_fn([], top, 91), -13.0, 0.9, -0.1, 2.4, 0.035, 0.36, wall_y(X), M["brick"], None, 91, 0.03)
    g = Geo("spil", M["brick"], bevel=0.012, seg=1)
    for y in (-11.4, -6.2, -1.0, 0.9):
        zt = 2.35; g.use(M["brick"]).box(X + 0.02, y, zt / 2, 0.50, 0.50, zt); g.use(M["coping"]).box(X + 0.02, y, zt + 0.06, 0.62, 0.62, 0.13)
    y = -12.6
    while y < 0.6:
        w = rs.uniform(0.45, 0.62)
        if abs(y + 3.4) > 1.7 and abs(y + 8.6) > 0.8 and rs.random() < 0.86:
            g.use(M["coping"]).box(X - 0.16 + rs.gauss(0, 0.01), y + w / 2, 2.27, 0.52, w - 0.015, 0.09, Euler((rs.gauss(0, 0.01), rs.gauss(0, 0.02), rs.gauss(0, 0.012))).to_matrix())
        y += w
    g.flush()
    CK.pile(X + 0.75, -3.4, 0.95, 0.42, 213, H(X + 0.75, -3.4) - 0.02, (0.8, 1.2), 1, 1); CK.pile(X + 0.6, -8.6, 0.6, 0.25, 214, H(X + 0.6, -8.6) - 0.02, (0.8, 1.2), 0, 1)
    # hattın geçtiği aralıkta demir parmaklık kanat, dibinde torba
    e = anchor("sgate", X, 1.0, 0.05, rz=-1.15); g = Geo("sgate", M["rust_dk"], parent=e)
    for z in (0.2, 1.05, 1.95):
        g.box(1.0, 0, z, 2.0, 0.035, 0.05)
    for k in range(15):
        g.cyl((0.04 + k * 0.137, 0, 0.12), (0.04 + k * 0.137, 0, 2.02 + 0.05 * (k % 2)), 0.011, n=7)
    g.flush()
    camp.sandbag_wall([(-16.7, 1.5), (-15.5, 1.75)], 4, 71)


# ------------------------------------------------------------------ hatlardaki parçalar
def wheel_rows(H):
    """Kör hatlarda sıralanmış teker takımları: eskiler pas içinde, tornadan çıkanların bandajı parlak."""
    if not getattr(train, "T", None):
        train.STEP = 24; train.tmats()
    rs = random.Random(83)
    rows = ((9.9, -13.6, [(0, 0), (1.52, 0), (3.1, 1), (4.62, 1), (6.2, 0)]), (12.9, -13.0, [(0, 0), (1.5, 0), (3.05, 0), (4.75, 0)]))
    for (y, x0, L) in rows:
        for (dx, fresh) in L:
            n = len(bpy.data.objects); old = set(bpy.data.objects); train.old_wheelset(0, 0, rs.gauss(0, 0.012), False, bool(fresh)); e = anchor("ws", x0 + dx, y, 0.21)
            for o in set(bpy.data.objects) - old:
                if o is not e and o.parent is None:
                    o.parent = e
    g = Geo("chocks", MAT["wood_dk"], bevel=0.01, seg=1)
    for (y, x0, L) in rows:
        for x in (x0 - 0.62, x0 + L[-1][0] + 0.62):
            for s in (-0.75, 0.75):
                g.box(x, y + s, 0.30, 0.26, 0.12, 0.15, Matrix.Rotation(rs.choice((-0.5, 0.5)), 3, "Y"))
    g.flush()
    old = set(bpy.data.objects); train.old_wheelset(0, 0, 0.9, True, False); e = anchor("wst", 13.4, 1.9, 0.0)
    for o in set(bpy.data.objects) - old:
        if o is not e and o.parent is None:
            o.parent = e
    # yaprak yay paketleri: tahta ızgara üstünde
    camp.pallet(g.use(MAT["wood_dk"]), -6.0, 11.0, H(-6.0, 11.0), 0.1); g.flush() if hasattr(g, "flush") else None
    springs(-6.0, 10.8, 0.15 + H(-6.0, 11.0), 3)


def springs(x, y, z, n, a=0.0):
    g = Geo("leafs", train.T["steel_old"], bevel=0.004, seg=1)
    for k in range(n):
        yy = y + k * 0.24
        for j in range(8):
            L = 1.05 * (1 - j * 0.105); pts = [(x + L * (t - 0.5), yy, z + 0.14 - j * 0.015 - 0.10 * (1 - (2 * t - 1) ** 2) * (L / 1.05) + 0.10) for t in np.linspace(0, 1, 9)]
            for p, q in zip(pts[:-1], pts[1:]):
                g.beam(p, q, 0.085, 0.013)
        g.use(train.T["iron"]).box(x, yy, z + 0.07, 0.10, 0.12, 0.16); g.use(train.T["steel_old"])
    g.flush()


def boiler_shell(H):
    """Sökülmüş kazan gövdesi: takoz üstünde, alev borularının ağzı görünür."""
    M = mats(); bx, by, r, L = 14.2, -3.9, 0.74, 3.6; g = Geo("boilerw", train.T["crust"], sharp=45)
    dent = [(-0.7, 1.2, 0.5, 0.10), (0.9, 2.0, 0.35, 0.07)]

    def P_(u, v):
        xx = -L / 2 + L * u; t = 2 * PI * v; rr = r
        for (dx, dt, dr, dd) in dent:
            q = math.hypot(xx - dx, ((t - dt + PI) % (2 * PI) - PI) * r) / dr; rr -= dd * math.exp(-q * q)
        return (bx + xx, by + rr * math.cos(t), 0.30 + r + rr * math.sin(t))
    g.grid(P_, 60, 56)
    for u in (-1.7, -0.6, 0.6, 1.7):
        g.use(M["rust_dk"]).tube([(bx + u, by + (r + 0.01) * math.cos(t * 2 * PI / 48), 0.30 + r + (r + 0.01) * math.sin(t * 2 * PI / 48)) for t in range(49)], 0.022, 6)
        for k in range(26):
            t = 2 * PI * k / 26
            for q in (-0.07, 0.07):
                g.rivet((bx + u + q, by + (r + 0.004) * math.cos(t), 0.30 + r + (r + 0.004) * math.sin(t)), (0, math.cos(t), math.sin(t)), 0.017)
    for s in (-1, 1):
        g.use(M["rust"]).lathe((bx + s * (L / 2 - 0.1), by, 0.30 + r), (s, 0, 0), [(0, r - 0.02), (0.01, 0.001)], 40, close=False)
        for iy in range(-5, 6):
            for iz in range(-5, 6):
                yy, zz = iy * 0.118 + (iz % 2) * 0.059, iz * 0.105
                if math.hypot(yy, zz) < r - 0.14:
                    c = (bx + s * (L / 2 - 0.09), by + yy, 0.30 + r + zz); g.use(M["rust_dk"]).cyl(c, (c[0] + s * 0.04, c[1], c[2]), 0.036, n=10); g.use(M["dark"]).cyl((c[0] + s * 0.04, c[1], c[2]), (c[0] + s * 0.044, c[1], c[2]), 0.026, n=10)
    g.flush()
    g = Geo("cribs", M["sleeper"], bevel=0.015, seg=1); rs = random.Random(12)
    for u in (-1.2, 1.2):
        g.box(bx + u, by, 0.10, 0.25, 1.9, 0.17, rs.gauss(0, 0.03))
        for s in (-1, 1):
            g.box(bx + u, by + s * 0.62, 0.27, 0.22, 0.3, 0.17, rs.gauss(0, 0.05))
    g.flush()


def stop_block(H):
    """Arka hattın başındaki tampon: eğri raylar, kalas."""
    x, y = camp.T2_X0, camp.T2; g = Geo("bufstop", MAT["rust"], bevel=0.0)
    for s in (-0.75, 0.75):
        g.tube([(x + 1.2, y + s, 0.14), (x + 0.5, y + s, 0.18), (x + 0.05, y + s, 0.50), (x - 0.15, y + s, 1.08)], 0.045, 8); g.beam((x - 0.35, y + s, 0.0), (x - 0.05, y + s, 0.88), 0.07, 0.07)
    g.use(MAT["sleeper"]).box(x - 0.02, y, 1.02, 0.20, 2.15, 0.24, 0.01); g.flush()


def todo():
    return {"tracks": camp.tracks, "kogus": camp.kogus, "fire": camp.campfire, "revir": camp.revir, "atolye": camp.atolye, "silahhane": camp.silahhane, "depo": camp.depo,
            "water": camp.water_tank, "side": side_wall, "works": works, "poles": camp.poles_cables, "hoist": camp.hoist, "wheels": wheel_rows, "boiler": boiler_shell, "stop": stop_block}


# ------------------------------------------------------------------ dağınıklık
def dress(H, K):
    rs = random.Random(4207); M = mats()
    ES.M_STRAW = ES.mat_straw()
    for a in ((-15.6, -6.9, 1.2, 0.5, 15, (1.0, 1.0)), (18.2, 9.4, 1.5, 0.55, 17, (1.2, 0.8)), (1.4, 14.7, 1.6, 0.45, 19, (1.4, 0.7)), (9.4, 13.4, 1.4, 0.45, 20, (1.4, 0.7))):
        CK.pile(a[0], a[1], a[2], a[3], a[4], H(a[0], a[1]) - 0.02, a[5], 4, 4)
    ES.heap_coal(M, 15.6, -0.6, 1.45, 0.85, 9, H(15.6, -0.6) - 0.02, (1.15, 0.85)); model("rusted_spade_01", 14.3, 0.45, 0.35, 0.9, 1.05, tilt=(0.5, 0.2)); model("hand_truck", 13.5, -0.9, 0.0, 2.2, 1.0)
    camp.scrap_heap(16.6, -7.3, 0.9, 0.45, 9)
    # ray ve travers istifi
    g = Geo("rstack", M["rust"], coll=None); y0 = 11.3
    for k in range(3):
        for i in range(6 - k):
            camp.rail(g, 7.2 + rs.uniform(-0.25, 0.25), 11.0 + rs.uniform(-0.3, 0.3), y0 + (i - (5 - k) / 2) * 0.17, 0.18 + k * 0.16)
    g.use(M["sleeper"])
    for xx in (7.8, 10.3):
        g.box(xx, y0, 0.10, 0.2, 1.5, 0.15)
    for k in range(3):
        for j in range(5 - k):
            if k % 2 == 0:
                g.box(1.3, 11.5 + j * 0.3 - 0.6, 0.11 + k * 0.17, 2.3, 0.24, 0.16, rs.gauss(0, 0.03))
            else:
                g.box(0.4 + j * 0.55, 11.5, 0.11 + k * 0.17, 0.24, 1.9, 0.16, rs.gauss(0, 0.03))
    g.flush()
    camp.spool(-0.6, 10.5, 0.55, 0.62, 0.35); camp.spool(12.8, 10.8, 0.42, 0.5, 1.2, flat=True)
    camp.barrel(-12.9, 1.7, 0.0, "rust", fire=True)
    for (px, py, m_) in ((-6.1, 10.05, "rust"), (15.9, 7.4, "green"), (16.5, 7.7, "rust")):
        camp.barrel(px, py, H(px, py), m_)
    for (n, x, y, z, a, s) in (("cardboard_box_01", -11.4, -6.7, 0.0, 0.3, 1.1), ("old_tyre", 13.9, 9.4, 0.08, 0.2, 1.0), ("sofa_02", 1.1, -3.6, 0.0, -1.1, 0.95), ("old_military_crate", 2.9, 10.6, 0.0, 0.2, 1.0),
                               ("plastic_crate_02", -1.5, 9.4, 0.0, 0.5, 1.0), ("industrial_storage_cart", 4.0, -7.0, 0.0, 0.2, 0.9), ("tool_cart", 1.0, -9.9, 0.0, 2.1, 1.0), ("rusted_wheel_rim_01", -14.9, 9.0, 0.05, 0.3, 1.0),
                               ("trashbag", 1.0, -8.6, 0.0, 0.3, 1.1), ("wooden_crate_02", 5.7, -10.2, 0.0, 0.5, 1.0), ("metal_trash_can", 17.4, 4.2, 0.1, 0.2, 1.0)):
        model(n, x, y, z, a, s, tilt=(PI / 2, 0.0) if n == "old_tyre" else (0, 0), part="_b$" if n == "old_military_crate" else None)
    camp.dead_tree(-15.6, -9.6, 5.2, 4); camp.dead_tree(20.0, 1.6, 5.0, 9)
    camp.prints(H)
    g = Geo("mud_planks", M["plank"], bevel=0.008, seg=1, coll=ground_coll)
    for (x, y, a, n) in ((-3.5, 13.1, 0.05, 3), (-2.2, -5.0, 0.05, 2), (12.9, 0.6, 1.4, 3), (4.0, -10.4, 1.57, 4)):
        for k in range(n):
            c, s = math.cos(a), math.sin(a); o = (k - (n - 1) / 2) * 0.27
            g.box(x - s * o + rs.gauss(0, 0.03), y + c * o, H(x, y) * 0.3 + 0.045 + rs.gauss(0, 0.006), rs.uniform(1.7, 2.3), 0.22, 0.04, Euler((rs.gauss(0, 0.03), rs.gauss(0, 0.012), a + rs.gauss(0, 0.05))).to_matrix())
    g.flush()
    scatter(H, rs)


def scatter(H, rs):
    """Döküntü, kâğıt ve bozkır otu (kuru saman tutamları)."""
    paths = [smooth_path(p) for (p, w, d) in camp.PATHS]; solid = camp.solids() + [(-14.6, -6.6, 8.8, 10.9), (-14.2, -6.8, 11.9, 13.9), (12.3, 16.1, -4.8, -3.0), (13.8, 17.4, -2.0, 0.8)]
    clear = lambda x, y: not any(a < x < b and c < y < d for (a, b, c, d) in solid[:5])
    pdist = lambda x, y: min(min(math.hypot(x - q[0], y - q[1]) for q in p[::2]) for p in paths)
    iv = lambda x, y, m_: in_view(np.float64(x), np.float64(y), m_)
    db = []
    for k in range(700):
        x, y = rs.uniform(-20, 21), rs.uniform(-11, 17)
        if iv(x, y, 0.5) and clear(x, y):
            db.append((x, y, H(x, y), rs.choice((0.04, 0.05, 0.06, 0.07, 0.09, 0.12, 0.16)) * (0.7 if pdist(x, y) < 0.8 else 1.0) * 1.3))
    CK.debris(db, 7, ground_coll)
    g = Geo("litter", MAT["paper"], sharp=80, coll=ground_coll)
    for k in range(60):
        x, y = rs.uniform(-18, 19), rs.uniform(-10, 15)
        if clear(x, y):
            a = rs.uniform(0, 6.3); w, h = rs.uniform(0.05, 0.13), rs.uniform(0.04, 0.10); z = H(x, y) + 0.02; c, s = math.cos(a), math.sin(a)
            g.use(MAT[rs.choice(["paper", "wood", "rust_dk", "wood_dk", "corr_b"])]).add([(x + c * px - s * py, y + s * px + c * py, z + rs.uniform(0, 0.03)) for (px, py) in ((-w, -h), (w, -h), (w, h), (-w, h))], [(0, 1, 2, 3)])
    g.flush()
    low, tall = [], []
    for k in range(15000):
        x, y = rs.uniform(-21, 23), rs.uniform(-11.0, 18)
        if not iv(x, y, 0.4) or not clear(x, y):
            continue
        d = pdist(x, y); yard = any(math.hypot((x - a) / ax, (y - b) / ay) < 1.0 for (a, b, ax, ay) in camp.YARDS); near = min(abs(y - camp.T1), abs(y - camp.T2) if x > 1 else 99)
        p = 0.6
        if d < 0.7 or yard:
            p = 0.015
        elif d < 1.2:
            p = 0.2
        elif near < 1.9:
            p = 0.12 if abs(y - camp.T1) < 1.9 else 0.45
        cl = camp._n2(x, y)
        if rs.random() < p * (0.30 + 1.6 * cl):
            (tall if cl > 0.75 and rs.random() < 0.55 else low).append((x, y))
    ES.steppe(H, 0, None, (0.07, 0.22), 5, low); ES.steppe(H, 0, None, (0.22, 0.62), 6, tall)
    pts = [(rs.uniform(-3, 21), camp.WALL_Y + rs.uniform(0.25, 0.7)) for _ in range(260)] + [(-16.95 + rs.uniform(0, 0.5), rs.uniform(-10.5, 0.4)) for _ in range(120)]
    ES.steppe(H, 0, None, (0.15, 0.62), 7, [p for p in pts if not GATE[0] - 0.2 < p[0] < GATE[1] + 0.2])


# ------------------------------------------------------------------ tren: üç iş hâli
def build_train(step, camp_mod=None, with_props=True):
    if step >= 24:                    # kalkış katmanı
        return train.build_full(step, camp_mod, with_props)
    root = train.build_full(24, camp_mod, False)
    if with_props:
        train.prop(props, step)
    return root


def props(S):
    """0: kazan boruları ve teker, 1: savaş vagonunun yayları, 2: kömür, su, son hazırlık. Çalışma şeridi y 6.7..8.0."""
    T = train.T; ty = camp.T1; rs = random.Random(900 + S); M = mats(); H = lambda x, y: 0.03
    g = Geo("pr", T["wood_dk"], bevel=0.008, seg=1)
    if S == 0:
        train.scaffold(3.1, 8.2, ty + 1.62, ty + 2.45, [1.45], rs)
        for (x, y) in ((9.6, 7.7), (12.0, 7.75)):
            train.trestle(g, x, y, 0.62, 0.95)
        for k in range(14):                 # sökülen alev boruları sehpada
            g.use(T["steel_old"] if k % 3 else T["rust"]).cyl((9.0 + rs.uniform(-0.15, 0.15), 7.35 + (k % 7) * 0.105, 0.71 + (k // 7) * 0.085), (12.7 + rs.uniform(-0.2, 0.2), 7.35 + (k % 7) * 0.105, 0.71 + (k // 7) * 0.085), 0.036, n=10)
        train.old_wheelset(-0.4, 7.75, 0.12, False, True)
        for (n, x, y, z, a, s, t) in (("tool_cart", 2.2, 7.6, 0.0, 0.2, 0.95, (0, 0)), ("portable_welding_cart", 8.7, 7.3, 0.0, 2.2, 0.95, (0, 0)), ("adjustable_wrench", 1.0, 7.2, 0.03, 0.4, 1.5, (PI / 2, 0)), ("sledgehammer_01", 0.6, 7.95, 0.05, 1.1, 1.0, (PI / 2, 0)),
                                      ("small_oil_can_01", 3.2, 7.2, 0.0, 0.4, 1.4, (0, 0)), ("wooden_crate_01", 13.2, 7.5, 0.0, 0.3, 0.9, (0, 0))):
            model(n, x, y, z, a, s, tilt=t)
        camp.FXP.append({"kind": "weld", "p": [8.4, ty + 1.0, 1.9], "s": 0.8})
    elif S == 1:
        for x in (-4.4, -7.4, -9.0):
            train.cribbing(g.use(T["wood_dk"] if x != -7.4 else T["plank"]), x, 7.35, 0.0, 0.48, rs)
        for x in (-5.2, -8.2):
            train.jack(g.use(T["iron"]), x, ty + 1.42, 0.10, 0.95)
        g.flush(); g = Geo("pr", T["wood_dk"], bevel=0.008, seg=1)
        camp.pallet(g, -2.6, 7.7, 0.0, 0.05); springs(-2.6, 7.45, 0.15, 3); springs(-6.0, 7.55, 0.04, 2)
        train.old_wheelset(1.5, 7.7, 0.06, False, True)
        for (n, x, y, z, a, s, t) in (("tool_cart", 0.1, 7.6, 0.0, 0.2, 0.95, (0, 0)), ("portable_welding_cart", -10.2, 7.6, 0.0, 2.0, 0.95, (0, 0)), ("metal_toolbox", -4.4, 7.35, 0.48, 0.3, 1.0, (0, 0)), ("sledgehammer_01", -3.9, 8.0, 0.05, 0.6, 1.0, (PI / 2, 0)),
                                      ("adjustable_wrench", -7.0, 7.9, 0.03, 1.4, 1.5, (PI / 2, 0)), ("oil_tin", 3.2, 7.2, 0.0, 0.4, 1.3, (0, 0))):
            model(n, x, y, z, a, s, tilt=t)
        camp.FXP.append({"kind": "weld", "p": [-8.6, ty + 1.35, 0.75], "s": 0.8})
    else:
        ES.heap_coal(M, -1.6, 7.75, 1.0, 0.55, 19, 0.02, (1.5, 0.55))
        a, b_ = Vector((-0.4, 7.9, 0.05)), Vector((-1.9, ty + 1.35, 1.95))                  # tendere kalas yol
        for q in (-0.27, 0.0, 0.27):
            o = Vector((0.85, 0.75, 0)).normalized() * q; g.use(T["plank"]).beam(a + o, b_ + o, 0.25, 0.045)
        g.use(T["rubber"] if "rubber" in T else MAT["rubber"]).tube([(-12.6, 7.0, 0.05), (-9.5, 7.7, 0.05), (-6.2, 7.35, 0.05), (-4.2, 7.6, 0.05), (-3.6, 7.0, 0.4), (-3.4, ty + 1.42, 1.6), (-3.3, ty + 0.9, 2.45)], 0.045, 9)
        for (n, x, y, z, a_, s, t) in (("rusted_spade_01", -0.7, 7.5, 0.35, 0.9, 1.05, (0.5, 0.2)), ("rusted_spade_01", -2.6, 8.05, 0.35, 2.0, 1.05, (0.45, -0.1)), ("wooden_military_crate", 1.6, 7.5, 0.0, 0.1, 1.0, (0, 0)), ("wooden_military_crate", 1.7, 7.5, 0.46, 0.2, 1.0, (0, 0)),
                                       ("wooden_military_crate", 2.6, 7.6, 0.0, -0.1, 1.0, (0, 0)), ("ammo_box", 3.3, 7.4, 0.0, 0.3, 1.0, (0, 0)), ("metal_jerrycan_green", 3.8, 7.5, 0.0, 0.3, 1.0, (0, 0)), ("metal_jerrycan", 4.1, 7.45, 0.0, 0.1, 1.0, (0, 0)), ("hand_truck", 5.0, 7.7, 0.0, 0.5, 1.0, (0, 0)), ("Lantern_01", 6.4, 7.2, 0.0, 0.2, 1.1, (0, 0))):
            model(n, x, y, z, a_, s, tilt=t)
    g.flush()


def work(k):
    ty = camp.T1
    W = {0: [(5.0, ty + 2.05, 5.0, 5.6, "wrench", 1.5), (7.0, ty + 2.12, 6.9, 5.6, "hammer", 1.5), (-0.4, 8.35, -0.4, 7.4, "wrench"), (10.8, 8.35, 10.8, 7.6, "hammer")],
         1: [(-5.6, 7.0, -5.8, 5.8, "wrench"), (-8.7, 7.0, -8.7, 5.8, "weld"), (-2.6, 8.35, -2.6, 7.6, "hammer"), (5.0, 7.0, 5.0, 6.4, "wrench")],
         2: [(-2.4, 8.45, -1.8, 7.7, "carry"), (3.2, 7.0, 3.2, 6.4, "wrench"), (7.6, 7.2, 8.0, 6.2, "idle"), (-9.6, 7.3, -9.6, 6.0, "talk")]}[k]
    return [dict({"p": [w[0], w[1]], "face": [w[2], w[3]], "role": w[4]}, **({"z": w[5]} if len(w) > 5 else {})) for w in W]


_spots = camp.spots


def spots(H):
    S = lambda x, y, tx, ty, role, **kw: dict({"p": [round(x, 2), round(y, 2)], "face": [round(tx, 2), round(ty, 2)], "role": role}, **kw)
    D = _spots(H)
    D["mezar"] = []
    D["atolye"] += [S(-10.4, 8.95, -10.4, 10.0, "hammer", tag="teker"), S(3.4, -8.0, 3.8, -11.0, "idle")]
    D["gezi"] = [S(-14.6, 3.2, -10, 3.2, "idle"), S(12.3, 0.6, 4, 1.4, "idle"), S(11.0, 8.9, 6, 7.0, "idle"), S(0.9, 9.3, 4, 7, "talk"), S(-12.3, 2.5, -12.8, 1.7, "idle"), S(1.9, -1.4, -2, -2.2, "talk"), S(16.6, 9.0, 12, 9, "idle"), S(-7.4, 8.6, -9, 10, "idle")]
    return D
