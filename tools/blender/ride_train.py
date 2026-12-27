"""Yol savaşının treni: en arkada üstü açık zırhlı savaş vagonu (torba, kaynaklı levha, dikenli tel, dövüş platformu), önünde çatısında
makineli yuvası olan kapalı yük vagonu. Tren sola gider; x = 0 vagonun arka ucudur, +x geride kalan yoldur.

Döşeme üstü DECK, duvar üstü DECK + WALL (metre, yerden). Yerleşim oyuna ride.json ile geçer (build_ride.py)."""
import math, random
from geo import *
import stock, camp, train
import campkit as CK
import carkit
from camp import model, text, anchor, corr_sheet

RZ = 0.275                      # ray üstü
AX, AL = -4.35, 8.0             # savaş vagonu: orta, boy
BX, BL = -12.05, 6.0            # yük vagonu
W2 = 1.34                       # yarı en
DECK = RZ + 1.07
WALL = 0.98
X0, X1 = AX - AL / 2, AX + AL / 2       # -8.35 .. -0.35
PLAT = (-8.05, -6.55)           # ön uçtaki dövüş platformu
PZ = DECK + 0.62
ROOF = RZ + 1.04 + 2.05 + 0.36  # yük vagonunun çatı tepesi
LAMPS = []                      # (x, y, z, renk, güç, tür[, hedef])
WHEELS = []                     # dönen teker boşları


def mats():
    camp.materials(); train.STEP = 24; train.tmats()
    M = dict(camp.MAT); M.update({k: v for k, v in train.T.items() if k not in M})
    M["bloody"] = mat_worn("r_floor", ("old_planks_02", 1.2, (0.55, 0.47, 0.40)), ("dirt", 0.9, (0.42, 0.33, 0.27)), 0.46, edge=0.2, rough=0.85, under_metal=0.0, dust=0.25)
    M["plate_n"] = mat_worn("r_plate", (0.105, 0.110, 0.104), ("rusty_metal_02", 1.0, (0.55, 0.41, 0.34)), 0.42, edge=0.45, streak=0.8, rough=0.55, metal=0.4, dirt=0.4, dust=0.2)
    M["plate_y"] = mat_worn("r_plate_y", (0.165, 0.118, 0.040), ("rusty_metal_04", 1.0, (0.50, 0.38, 0.31)), 0.58, edge=0.5, streak=0.9, rough=0.7, metal=0.1, dirt=0.65, dust=0.3)
    M["plate_b"] = mat_worn("r_plate_b", (0.058, 0.080, 0.092), ("rusty_metal_03", 1.0, (0.52, 0.38, 0.30)), 0.48, edge=0.5, streak=0.8, rough=0.6, metal=0.15, dirt=0.5, dust=0.2)
    M["lens_r"] = mat_flat("r_lens_r", (0.9, 0.04, 0.02), 0.25, emit=14.0, var=0.0)
    M["wire"] = mat_steel("r_wire", (0.22, 0.20, 0.18), 0.5, 0.8)
    return M


def wheels(M, cx, base, coll=None):
    """Dönen tekerlek takımları (her biri kendi boşuna bağlı; build_ride.py kare kare çevirir)."""
    for xw in (-base, base):
        e = anchor("whl", cx + xw, 0.0, RZ + stock.R_W)
        g = Geo("wheelset", M["rust"], parent=e, coll=coll)
        stock.wheelset(g, 0.0, 0.0, stock.R_W, spokes=10, mats=(M["buffer"], M["rust_dk"]), hub=0.09)
        g.flush(); WHEELS.append(e)


def coil(p0, p1, r=0.17, pitch=0.2, seed=1, M=None):
    """Dikenli tel rulosu: ezik helis + dikenler."""
    rs = random.Random(seed); p0, p1 = Vector(p0), Vector(p1); L = (p1 - p0).length; F = frame(p1 - p0)
    n = int(L / pitch * 18); g = Geo("coil", M["wire"]); pts = []
    for i in range(n + 1):
        a = 2 * PI * i / 18; k = 1 + 0.12 * math.sin(i * 0.31 + seed) + rs.gauss(0, 0.015)
        u = min(1.0, max(0.0, i / n))
        pts.append(p0.lerp(p1, u) + F @ Vector((math.cos(a) * r * k, math.sin(a) * r * k * 0.92, r * (0.75 + 0.35 * math.sin(i * 0.17 + seed)) * math.cos(a + 0.9))))
    g.tube(pts, 0.0055, 5)
    for i in range(3, n, 4):
        d = Vector((rs.gauss(0, 1), rs.gauss(0, 1), rs.gauss(0, 1))).normalized() * 0.032
        g.cyl(pts[i] - d, pts[i] + d, 0.0035, n=4)
    g.flush()


def plate(g, M, cx, y, cz, w, h, s, mat, rs, th=0.02, rot=None):
    """Kaynakla tutturulmuş, köşeleri kesik, perçinli zırh levhası (yan yüz, s = ±1 dışarı)."""
    a = rs.gauss(0, 0.012) if rot is None else rot
    R = Matrix.Rotation(a, 3, "Y"); c = Vector((cx, y, cz)); cut = rs.choice((0.0, 0.07, 0.1))
    pts = [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2 - cut), (w / 2 - cut, 0, h / 2), (-w / 2 + cut * 0.6, 0, h / 2), (-w / 2, 0, h / 2 - cut * 0.6)]
    if s < 0:
        pts = pts[::-1]
    g.use(mat).poly([c + R @ Vector(p) for p in pts][::-1], Vector((0, s * th, 0)))
    n = max(2, int(w / 0.16))
    g.use(M["steel_old"])
    for i in range(n + 1):
        for q in (-1, 1):
            g.rivet(c + R @ Vector((-w / 2 + 0.05 + i * (w - 0.1) / n, s * th, q * (h / 2 - (0.05 if q < 0 else 0.05 + cut)))), (0, s, 0), 0.018)
    g.use(M["rust_dk"])
    for sx in (-1, 1):
        g.tube([c + R @ Vector((sx * w / 2, s * 0.012, -h / 2 + 0.03 + (h - 0.12) * i / 9 + rs.uniform(-0.008, 0.008))) for i in range(10)], [0.009 + 0.004 * (i % 2) for i in range(10)], 5)


def battle_wagon(M):
    rs = random.Random(41)
    root = anchor("wagA", AX, 0, RZ)
    stock.underframe(M, AL, root, None, base=2.45, rnd=rs, wheels=False)
    wheels(M, AX, 2.45)
    # döşeme: çizik, kanlı kalaslar + saç yama
    g = Geo("floor", M["bloody"], bevel=0.006, seg=1, coll=ground_coll)
    k = X0
    while k < X1 - 0.02:
        w = rs.uniform(0.15, 0.21); w = min(w, X1 - k)
        g.box(k + w / 2, 0, DECK - 0.03 + rs.gauss(0, 0.003), w - 0.008, W2 * 2 - 0.06, 0.05, rs.gauss(0, 0.003)); k += w
    g.use(M["armor3"]).box(-2.55, 0.35, DECK + 0.002, 1.25, 0.85, 0.012, 0.06); g.box(-5.3, -0.45, DECK + 0.002, 0.9, 0.75, 0.012, -0.1)
    g.flush()
    # yan duvarlar: asıl tahta borda + üstüne kaynatılmış uyumsuz levhalar
    g = Geo("wallw", M["wood_red"], bevel=0.006, seg=1)
    for s in (-1, 1):
        for i in range(4):
            g.box(AX, s * (W2 - 0.03) + rs.gauss(0, 0.003), RZ + 1.12 + i * 0.155, AL, 0.036, 0.147, Matrix.Rotation(rs.gauss(0, 0.002), 3, "Y"))
    for i in range(4):
        g.box(X1 - 0.02, 0, RZ + 1.12 + i * 0.155, 0.036, W2 * 2 - 0.08, 0.147); g.box(X0 + 0.02, 0, RZ + 1.12 + i * 0.155, 0.036, W2 * 2 - 0.08, 0.147)
    g.flush()
    g = Geo("wallp", M["plate_n"], bevel=0.005, seg=1)
    pal = ["plate_n", "armor3", "armor2", "plate_b", "armor", "plate_y", "plate_n", "corr"]
    for s in (1, -1):
        x = X0 + 0.02; k = 0 if s > 0 else 3
        while x < X1 - 0.1:
            w = min(rs.uniform(0.85, 1.45), X1 - x); h = rs.uniform(0.62, 0.80); nm = pal[k % len(pal)]
            y = s * (W2 + 0.035 + 0.014 * (k % 2)); zc = DECK + WALL - h / 2 - rs.uniform(0.0, 0.03)
            if nm == "corr":
                corr_sheet(g.use(M["corr_b"]), (x, y + s * 0.02, zc - h / 2), (1, 0, 0), (0, 0, 1), w, h, 0.016, 0.076, 0.0, rs, 0.03)
            else:
                plate(g, M, x + w / 2, y, zc, w + 0.05, h, s, M[nm], rs)
                if k % 3 == 1:
                    train.slit(g, x + w / 2, y + s * 0.02, zc + 0.1, s, 0.32)
            x += w; k += 1
        # dikmeler ve üst kuşak
        for i in range(7):
            xx = X0 + 0.08 + i * (AL - 0.16) / 6
            g.use(M["rust_dk"]).box(xx, s * (W2 + 0.015), RZ + 1.28, 0.08, 0.07, 0.62)
            g.beam((xx, s * (W2 - 0.06), DECK + 0.05), (xx, s * (W2 - 0.03), DECK + WALL + 0.02), 0.05, 0.05)
        g.use(M["rust_dk"]).box(AX, s * (W2 + 0.0), DECK + WALL + 0.012, AL, 0.07, 0.045)
        g.box(AX, s * (W2 + 0.03), RZ + 1.02, AL + 0.03, 0.07, 0.09)
    # etek levhaları: tekerleklerin üstünü örter, alt kısmı açık
    for s in (1, -1):
        for (cx, w, nm) in ((-7.35, 1.1, "armor2"), (-4.35, 2.2, "plate_n"), (-1.35, 1.1, "armor3")):
            plate(g, M, cx, s * (W2 - 0.08), RZ + 0.70, w, 0.42, s, M[nm], rs, rot=0.0)
    g.flush()
    # arka duvar: kalın levhalar, sivri demirler, mazgallar
    g = Geo("tail", M["armor"], bevel=0.007, seg=1)
    xt = X1 + 0.03
    for (cy, w, nm, h) in ((-0.95, 0.86, "armor3", 0.98), (-0.02, 1.02, "armor", 1.08), (0.95, 0.86, "plate_n", 0.96)):
        g.use(M[nm]).box(xt, cy, DECK + 0.06 + h / 2, 0.024, w, h)
        for i in range(6):
            for zz in (0.12, h - 0.02):
                g.use(M["steel_old"]).rivet((xt + 0.012, cy - w / 2 + 0.06 + i * (w - 0.12) / 5, DECK + zz), (1, 0, 0), 0.02)
    g.use(M["rust_dk"]).box(xt, 0, DECK + WALL + 0.02, 0.07, W2 * 2 + 0.1, 0.05); g.box(xt, 0, DECK + 0.02, 0.09, W2 * 2 + 0.1, 0.1)
    for s in (-1, 1):
        g.box(xt, s * (W2 + 0.02), DECK + 0.5, 0.08, 0.08, 1.06)
    for i in range(9):       # tırmanana karşı demir çubuklar
        y = -1.2 + 2.4 * i / 8; a = rs.uniform(-0.2, 0.2)
        g.use(M["rust"]).cyl((xt + 0.01, y, DECK + 0.32 + 0.1 * (i % 2)), (xt + 0.33 + rs.uniform(-0.05, 0.05), y + a * 0.25, DECK + 0.50 + rs.uniform(-0.1, 0.08)), 0.014, 0.004, n=7)
    g.flush()
    # yan dikenler
    g = Geo("spikes", M["rust"])
    for s in (-1, 1):
        for i in range(15):
            x = X0 + 0.35 + i * 0.52
            g.cyl((x, s * (W2 + 0.05), DECK + 0.38), (x + rs.uniform(-0.05, 0.1), s * (W2 + 0.34 + rs.uniform(-0.05, 0.05)), DECK + 0.56 + rs.uniform(-0.08, 0.08)), 0.012, 0.0035, n=6)
    g.flush()
    # torbalar: arka duvarın içi iki sıra, yanlarda üst kuşağın içinde
    CK.bag_wall([(X1 - 0.30, -1.06), (X1 - 0.30, 1.06)], 6, 5, DECK, gaps=0.15)
    CK.bag_wall([(X1 - 0.75, 1.10), (-6.5, 1.10)], 5, 6, DECK, gaps=0.25)
    CK.bag_wall([(X1 - 0.75, -1.10), (-6.5, -1.10)], 6, 7, DECK, gaps=0.2)
    coil((X0 + 0.3, W2 + 0.12, DECK + WALL + 0.10), (X1 - 0.2, W2 + 0.12, DECK + WALL + 0.10), 0.13, 0.17, 3, M)
    coil((X0 + 0.3, -W2 - 0.12, DECK + WALL + 0.12), (X1 - 0.2, -W2 - 0.12, DECK + WALL + 0.12), 0.15, 0.17, 4, M)
    coil((X1 + 0.13, -1.25, DECK + 0.13), (X1 + 0.13, 1.25, DECK + 0.13), 0.12, 0.16, 5, M)
    # yazı ve işaretler
    text("SON TREN", (-3.3, W2 + 0.115, RZ + 1.30), (1, 0, 0), (0, 0, 1), 0.30, M["paint_w"], "BlackOpsOne.ttf", 0.12, 3)
    text("28", (-6.95, W2 + 0.115, RZ + 1.32), (1, 0, 0), (0, 0, 1), 0.34, M["paint_r"], "BlackOpsOne.ttf", 0.05, 4)
    platform(M, rs)
    clutter(M, rs)
    masts(M)


def platform(M, rs):
    """Ön uçta yarım kat yukarıda ikinci makineli ile bombaatar için dövüş yeri."""
    g = Geo("plat", M["plank"], bevel=0.007, seg=1)
    a, b = PLAT
    for i in range(int((b - a) / 0.2)):
        g.use(M["plank"]).box(a + 0.1 + i * 0.2, 0, PZ - 0.025 + rs.gauss(0, 0.003), 0.19, 2.42, 0.05, rs.gauss(0, 0.006))
    for x in (a + 0.06, b - 0.06):
        for y in (-1.12, 0.0, 1.12):
            g.use(M["wood_dk"]).box(x, y, (DECK + PZ) / 2 - 0.02, 0.1, 0.1, PZ - DECK - 0.04)
        g.box(x, 0, PZ - 0.09, 0.08, 2.4, 0.1)
    g.beam((b - 0.06, -1.1, DECK + 0.05), (b - 0.06, 0.0, PZ - 0.1), 0.03, 0.08, up=(1, 0, 0)); g.beam((b - 0.06, 1.1, DECK + 0.05), (b - 0.06, 0.0, PZ - 0.1), 0.03, 0.08, up=(1, 0, 0))
    g.flush()
    g = Geo("platfl", M["plank"], coll=ground_coll); g.box((a + b) / 2, 0, PZ - 0.02, b - a, 2.4, 0.03); g.flush()
    CK.bag_wall([(b - 0.05, 0.22), (b - 0.05, 1.18)], 3, 21, PZ, gaps=0.1); CK.bag_wall([(b - 0.05, -1.18), (b - 0.05, -0.22)], 3, 22, PZ, gaps=0.1)
    CK.bag_wall([(a + 0.1, -1.2), (b - 0.1, -1.2)], 3, 23, PZ, gaps=0.2)
    g = Geo("platp", M["plate_b"], bevel=0.006, seg=1)
    plate(g, M, (a + b) / 2, 1.24, PZ + 0.20, 1.42, 0.52, 1, M["plate_b"], rs)
    g.flush()


def clutter(M, rs):
    """Döşemedeki eşya: cephane, bidon, boş kovan yığını, ilkyardım, soba yok (kıvılcım tehlikesi), battaniye."""
    model("ammo_box", -1.55, 0.62, DECK, 0.3); model("ammo_box", -1.62, 0.60, DECK + 0.19, -0.1); model("ammo_box", -3.4, -0.55, DECK, 1.3)
    model("old_military_crate", -4.95, 0.12, DECK, 0.12, 0.8); model("wooden_military_crate", -5.95, -0.55, DECK, 1.62, 0.7)
    model("metal_jerrycan_green", -5.55, 0.72, DECK, 0.5); model("metal_jerrycan", -5.82, 0.70, DECK, 0.1)
    model("medical_box", -3.75, 0.70, DECK, 0.4, 0.8); model("vintage_radio_transceiver", -4.95, 0.10, DECK + 0.45, -1.4, 0.9)
    model("wooden_crate_01", -6.15, 0.65, DECK, 0.3, 0.6)
    g = Geo("brass", M["brass"])
    for i in range(420):
        c = rs.choice(((-1.7, 0.1), (-2.6, 0.75), (-2.6, -0.75), (-4.2, 0.7), (-1.1, -0.6))); x, y = c[0] + rs.gauss(0, 0.22), max(-0.92, min(0.92, c[1] + rs.gauss(0, 0.2))); a = rs.uniform(0, 6.3)
        g.cyl((x, y, DECK + 0.012), (x + math.cos(a) * 0.045, y + math.sin(a) * 0.045, DECK + 0.012 + rs.uniform(0, 0.01)), 0.0075, n=6)
    g.flush()
    # kahramanın basamağı: demiryolu traversinden alçak sahanlık
    g = Geo("step", M["sleeper"], bevel=0.014, coll=ground_coll)
    for i in range(4):
        g.box(-2.42 + i * 0.27, -0.02, DECK + 0.10, 0.25, 0.95, 0.18, rs.gauss(0, 0.01))
    g.flush()
    # duvara asılı eşya
    g = Geo("rack", M["rust_dk"], bevel=0.0)
    for (xa, xb) in ((-6.35, -5.35), (-1.35, -0.62)):       # bidon rafı
        for zz in (RZ + 0.98, RZ + 1.24):
            g.box((xa + xb) / 2, W2 + 0.28, zz, xb - xa, 0.02, 0.03)
            for q in (xa, xb):
                g.box(q, W2 + 0.18, zz, 0.02, 0.22, 0.03)
        g.box((xa + xb) / 2, W2 + 0.18, RZ + 0.96, xb - xa, 0.22, 0.012)
    g.use(M["rust"])
    for (xx, L) in ((-3.95, 1.5), (-0.95, 1.1)):
        g.cyl((xx - L / 2, W2 + 0.13, RZ + 1.05), (xx + L / 2, W2 + 0.13, RZ + 1.03), 0.022, n=8)
    g.flush()
    for i, (x, nm) in enumerate(((-6.18, "metal_jerrycan_green"), (-5.95, "metal_jerrycan"), (-5.72, "metal_jerrycan_green"), (-1.18, "metal_jerrycan"), (-0.92, "metal_jerrycan_green"))):
        model(nm, x, W2 + 0.18, RZ + 0.975, PI / 2 + rs.uniform(-0.1, 0.1), 0.9)
    from geo import cable
    for (x0, x1, dz) in ((-3.0, -2.2, 0.16), (-2.2, -1.5, 0.11)):
        cable((x0, W2 + 0.12, RZ + 1.12), (x1, W2 + 0.12, RZ + 1.12), dz, 0.012, M["rust"], 12)
    model("rusted_spade_01", -4.35, W2 + 0.12, RZ + 1.02, 0.0, 1.0, tilt=(0.12, PI / 2 - 0.05))
    model("old_tyre", -7.55, W2 + 0.22, RZ + 1.52, 0.2, 1.0, tilt=(PI / 2 - 0.06, 0)); model("wooden_axe", -5.0, -0.92, DECK + 0.1, 1.5, 1.0)


def masts(M):
    """Arka ışıldak direği (yola ve kovalayana bakar), kırmızı kuyruk fenerleri, ampul dizisi, telsiz anteni."""
    g = Geo("mast", M["rust_dk"], bevel=0.0)
    xm, ym = X1 - 0.12, -W2 + 0.02
    g.cyl((xm, ym, DECK), (xm, ym, DECK + 2.25), 0.03, n=12)
    g.cyl((xm - 0.7, ym, DECK + 0.95), (xm, ym, DECK + 1.75), 0.016, n=8)
    d = Vector((1.0, 0.10, -0.30)).normalized(); c = Vector((xm + 0.10, ym + 0.02, DECK + 2.32))
    g.use(M["armor2"]).lathe(c - d * 0.17, d, [(0, 0.001), (0.01, 0.09), (0.07, 0.17), (0.28, 0.21), (0.29, 0.225), (0.33, 0.225), (0.33, 0.205)], 32, close=False)
    g.beam((xm, ym - 0.2, DECK + 2.16), (xm, ym + 0.2, DECK + 2.16), 0.03, 0.03)
    for s in (-1, 1):
        g.beam((xm, ym + s * 0.2, DECK + 2.15), (xm + 0.06, ym + s * 0.22, DECK + 2.34), 0.02, 0.03, up=(1, 0, 0))
    g.use(M["lens_on"]).lathe(c + d * 0.14, d, [(0, 0.2), (0.015, 0.12), (0.022, 0.001)], 24, close=False)
    LAMPS.append((c.x + d.x * 0.2, c.y + d.y * 0.2, c.z + d.z * 0.2, (1.0, 0.92, 0.78), 24000, "spot", (12.0, 0.7, 0.0), 50))
    # ikinci ışıldak: yakın yan, yola doğru geniş
    xm2, ym2 = X1 - 0.10, W2 - 0.02
    g.use(M["rust_dk"]).cyl((xm2, ym2, DECK + 0.9), (xm2, ym2, DECK + 1.5), 0.024, n=10)
    d2 = Vector((0.92, 0.5, -0.34)).normalized(); c2 = Vector((xm2 + 0.08, ym2 + 0.06, DECK + 1.58))
    g.use(M["armor3"]).lathe(c2 - d2 * 0.12, d2, [(0, 0.001), (0.01, 0.06), (0.05, 0.11), (0.19, 0.14), (0.20, 0.15), (0.22, 0.15), (0.22, 0.135)], 26, close=False)
    g.use(M["lens_on"]).lathe(c2 + d2 * 0.09, d2, [(0, 0.13), (0.012, 0.07), (0.016, 0.001)], 20, close=False)
    LAMPS.append((c2.x + d2.x * 0.16, c2.y + d2.y * 0.16, c2.z + d2.z * 0.16, (1.0, 0.86, 0.66), 5200, "spot", (7.0, 5.0, 0.0), 78))
    LAMPS.append((X1 + 1.6, -0.6, DECK + 2.6, (1.0, 0.80, 0.56), 420, "fill"))      # ışıldakların saca vurup dağılan payı: kuyruğa asılanlar seçilsin
    for s in (-1, 1):       # kuyruk feneri
        p = Vector((X1 + 0.10, s * 1.18, DECK + 0.98))
        g.use(M["rust_dk"]).box(p.x - 0.03, p.y, p.z, 0.10, 0.13, 0.17); g.cyl((p.x, p.y, p.z + 0.09), (p.x, p.y, p.z + 0.14), 0.03, n=10)
        g.use(M["lens_r"]).lathe((p.x + 0.02, p.y, p.z), (1, 0, 0), [(0, 0.052), (0.012, 0.035), (0.017, 0.001)], 18, close=False)
        LAMPS.append((p.x + 0.12, p.y, p.z, (1.0, 0.10, 0.05), 16, "point"))
    # anten ve ampul dizisi
    g.use(M["cable"]).tube([(-6.3, -1.22, PZ + 0.2), (-6.32, -1.22, PZ + 1.9), (-6.42, -1.2, PZ + 2.7)], [0.012, 0.007, 0.004], 6)
    g.use(M["rust_dk"]).cyl((-5.6, -W2 + 0.02, DECK), (-5.6, -W2 + 0.02, DECK + 2.0), 0.022, n=8)
    g.flush()
    from geo import cable
    pts = cable((xm, ym, DECK + 2.1), (-5.6, -W2 + 0.02, DECK + 1.98), 0.22, 0.008, M["cable"], 24)
    g = Geo("bulbs", M["bulb"])
    for i in (4, 10, 16, 21):
        p = pts[i]; g.use(M["rust_dk"]).cyl((p.x, p.y, p.z), (p.x, p.y, p.z - 0.06), 0.018, n=8); g.use(M["lens_on"]).ball((p.x, p.y, p.z - 0.09), 0.032, 10, 7)
        if i in (4, 10, 16):
            LAMPS.append((p.x, p.y + 0.22, p.z - 0.14, (1.0, 0.66, 0.36), 105, "point"))
    g.flush()


def freight_wagon(M):
    root = anchor("wagB", BX, 0, RZ)
    inf = stock.freight(M, BL, parent=root, seed=15, opening=1.7, door_shift=-0.1, wheels=False)
    wheels(M, BX, 1.7)
    stock.roof(M, BL, inf["W"], inf["zt"], inf["rise"], M["corr_b"], parent=root, seed=6, vents=0)
    rs = random.Random(9); f = inf["f"]
    g = Geo("b_arm", M["armor"], bevel=0.006, seg=1)
    for (cx, nm) in ((BX + 2.2, "armor2"), (BX - 2.2, "armor3")):
        for s in (1, -1):
            plate(g, M, cx, s * (f + 0.05), RZ + 1.95, 1.4, 1.0, s, M[nm], rs); train.slit(g, cx, s * (f + 0.07), RZ + 2.15, s, 0.4)
    # çatı döşemesi: makineli ve nişancı için kalas sahanlık
    zr = ROOF + 0.06; xa, xb = BX + 0.35, BX + BL / 2 - 0.02
    for i in range(int(2.3 / 0.19)):
        g.use(M["plank"]).box((xa + xb) / 2, -1.06 + i * 0.193, zr - 0.02 + rs.gauss(0, 0.003), xb - xa + rs.uniform(-0.06, 0.06), 0.18, 0.045)
    for x in (xa + 0.15, (xa + xb) / 2, xb - 0.15):
        g.use(M["wood_dk"]).box(x, 0, zr - 0.09, 0.09, 2.3, 0.09)
        for s in (-1, 1):
            g.box(x, s * 1.05, zr - 0.22, 0.08, 0.08, 0.3)
    g.flush()
    g = Geo("b_floor", M["plank"], coll=ground_coll); g.box((xa + xb) / 2, 0, zr - 0.02, xb - xa, 2.3, 0.03); g.flush()
    CK.bag_wall([(xb - 0.10, -1.05), (xb - 0.10, 1.05)], 4, 31, zr, gaps=0.1); CK.bag_wall([(xa + 0.1, 1.02), (xb - 0.35, 1.02)], 2, 32, zr, gaps=0.1); CK.bag_wall([(xa + 0.1, -1.02), (xb - 0.35, -1.02)], 3, 33, zr, gaps=0.1)
    model("ammo_box", xa + 0.35, -0.55, zr, 0.5); model("ammo_box", xa + 0.4, 0.62, zr, 1.4)
    # iki vagon arasında geçit kalası ve zincirler
    g = Geo("gang", M["plank"], bevel=0.006, seg=1)
    for i in range(3):
        g.box((X0 + BX + BL / 2) / 2, -0.28 + i * 0.27, DECK + 0.02, X0 - (BX + BL / 2) + 0.7, 0.25, 0.045, rs.gauss(0, 0.01))
    g.flush()
    from geo import cable
    for s in (-1, 1):
        cable((BX + BL / 2, s * 1.1, RZ + 1.5), (X0, s * 1.15, RZ + 1.45), 0.16, 0.014, M["rust_dk"], 14)


def build():
    M = mats()
    battle_wagon(M); freight_wagon(M)
    return M


def layout():
    """Oyunun yerleşimi (metre)."""
    zr = ROOF + 0.06
    return {
        "deck": DECK, "wall": WALL, "plat": [PLAT[0], PLAT[1], PZ], "x0": X0, "x1": X1, "w2": W2, "roof": [BX + 0.35, BX + BL / 2 - 0.02, zr],
        "hero": [-1.92, -0.02, DECK + 0.19],
        "posts": [[-1.02, 0.62, DECK], [-1.02, -0.62, DECK], [-2.95, 0.72, DECK], [-2.95, -0.72, DECK], [-4.25, 0.72, DECK], [-4.25, -0.74, DECK], [-5.45, 0.38, DECK], [-5.6, -0.2, DECK]],
        "perch": [BX + BL / 2 - 0.62, 0.55, zr],
        "nests": [{"kind": "mg", "p": [BX + BL / 2 - 0.75, -0.42, zr]}, {"kind": "mg", "p": [-7.25, 0.55, PZ]}, {"kind": "agl", "p": [-7.25, -0.6, PZ]}],
        "lamps": [[l[0], l[1], l[2], l[5], list(l[3])] for l in LAMPS if l[5] != "fill"],
    }
