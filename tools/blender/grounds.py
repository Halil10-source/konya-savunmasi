"""Yeni savaş alanları: gar aynı kalır, önündeki alan değişir. build_front.py --place rails|harbor ile çağrılır.

rails : terminal perondaki raylar. Tampon takozları, balast, makas, terk edilmiş ekspres vagonu, devrilmiş yük vagonu,
        çökmüş peron sundurması; önde ikinci peronun alçak kenarı.
harbor: liman sahası. Beton rıhtım, vinç rayı, iki kat konteyner, devrilmiş konteyner, kızakta balıkçı teknesi,
        portal vinç ayağı; önde babalar, tetrapodlar, ağ ve şamandıralar.
Batı yanı (avlu, merdiven, teras) street.station() ile kurulur ve birleştirmede sokağın gar kesitinden gelir
(compose_front.py); bu yüzden x < 2.6 m'deki zemin sokakla aynıdır. Yürünen bant düzdür (z = 0)."""
import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix
from common import *
import common, ruins, parts, street, stock, camp
from geo import Geo, mat_worn, mat_cloth, mat_flat, cable, PI
from ruinkit import *

XE = 31.0


class Yard:
    """Ortak kurulum: malzemeler, moloz takımı, ateş/engel/kayıt yardımcıları, sokakla aynı batı zemini."""

    def __init__(self, G, seed, burn, rubs):
        self.G = G
        self.m, self.MAT = G["m"], G["MAT"]
        m = self.m
        self.S = 1.0 / m(1.0)
        self.R = random.Random(seed)
        burn = burn + [(-2.9, -0.4, 0.8, 0.8)]
        rubs = rubs + [(-8.0, 7.6, 1.6, 0.9), (4.0, 11.5, 2.4, 0.9), (-4.4, 9.6, 1.8, 0.8)]
        street.materials(self.MAT, m, {"burn": [(m(x), m(y), r, k) for (x, y, r, k) in burn], "rubble": [(m(x), m(y), r, k) for (x, y, r, k) in rubs]})
        self.C = camp.materials()
        self.K = ruins.Kit(G, seed + 5); self.K.xmax = 99.0
        MAT = self.MAT
        self.K.chunk_mats = [MAT["chunk"], MAT["chunk2"], MAT["conc"], MAT["brick"], MAT["brick"]]
        self.gm, self.pile = self.K.gm, self.K.rubble_pile
        self.BAGS = [MAT["bag1"], MAT["bag2"], MAT["bag3"]]
        self.RX0 = G["ROAD_X0"] * self.S

    def fire(self, x, y, z, s, e=1200, dz=0.7, colr=(1.0, 0.46, 0.14)):
        m = self.m
        self.G["FXP"].append({"kind": "fire", "p": [m(x), m(y), m(z)], "s": s})
        if e:
            self.G["LIGHTS"].append((m(x), m(y), m(z + dz), colr, e, "fire"))

    def lamp(self, x, y, z, e=420, colr=(1.0, 0.68, 0.36), s=0.8):
        m = self.m
        self.G["LIGHTS"].append((m(x), m(y), m(z), colr, e, "lamp"))
        self.G["FXP"].append({"kind": "lamp", "p": [m(x), m(y), m(z)], "s": s, "cold": colr[2] > 0.8})

    def obst(self, x, y, r):
        self.G["OBST"].append({"kind": "circle", "c": [self.m(x), self.m(y)], "r": self.m(r)})

    def flare(self, x, y):
        m = self.m
        self.G["LIGHTS"].append((m(x), m(y), m(0.35), (1.0, 0.07, 0.04), 260, "flare"))
        self.G["FXP"].append({"kind": "flare", "p": [m(x), m(y), m(0.02)], "s": 1.0})

    def tuft(self, x, y, z=0.0, big=1.0):
        R, k = self.R, self.R.random()
        if k < 0.5:
            self.gm("grass_medium_02", x, y, z, part="^grass_medium_02_%s" % R.choice("abcde"), scale=R.uniform(0.8, 1.5) * big)
        elif k < 0.8:
            self.gm("shrub_03", x, y, z, part="^shrub_03_%s" % R.choice("abcd"), scale=R.uniform(0.8, 1.6) * big)
        else:
            self.K.tuft(x, y, z, big * 0.8)

    def west(self):
        """Avlu, arsa ve arsa duvarının batı ucu: sokak sahnesindekiyle aynı."""
        MAT, R, RX0 = self.MAT, self.R, self.RX0
        field("yard", -6.0, RX0 - 0.1, -9.6, 9.0, 0.06, lambda X, Y: (fbm(X, Y, 0.4, 4, 91) - 0.5) * 0.07 + (fbm(X, Y, 2.2, 3, 92) - 0.5) * 0.02, MAT["yard"])
        field("lot", -18.0, XE, 9.0, 20.0, 0.1, lambda X, Y: (fbm(X, Y, 0.28, 5, 95) - 0.45) * 0.55 * np.clip((Y - 9.0) / 2.0, 0, 1) - 0.01, MAT["lot"])
        field("lot_w", -18.0, -5.9, 7.7, 9.05, 0.08, lambda X, Y: (fbm(X, Y, 0.6, 4, 98) - 0.5) * 0.06 - 0.005, MAT["lot"])
        field("back", -18.0, XE, -22.0, -9.6, 0.15, lambda X, Y: (fbm(X, Y, 0.3, 4, 97) - 0.5) * 0.5 * np.clip((-9.6 - Y) / 1.5, 0, 1) - 0.01, MAT["lot"])
        y = -6.4
        while y < 6.2:
            raw_box(RX0 - 0.05, y + 0.5, -0.2, 0.15, 0.97, 0.225 + R.uniform(-0.03, 0.02), MAT["curb"], rz=R.uniform(-0.04, 0.04), bev=0.02, coll=ground_coll)
            y += 1.0
        self.gm("concrete_road_barrier_02", 1.9, 8.6, 0.0, rot=0.1, ground=False)
        ruined_wall("lowwall", 1.0, 5.6, -0.1, 1.3, wall_x(11.4), MAT["brickw"], MAT["pl_grey"], [(1.8, 0.9, 0.4), (4.4, 0.8, 0.5)], (), 55, 0.24, lambda u: 0.55 + 0.5 * np.sin(u * 0.9) + 0.2 - np.clip(u - 4.6, 0, 1) * 1.2, peel=0.55)
        self.pile(3.2, 12.6, 2.4, 0.8, 212, n=90, squash=(1.3, 0.7), planks=6, rebar=6)
        self.pile(-4.6, 10.6, 2.0, 0.75, 213, n=80, squash=(1.2, 0.8), planks=5, rebar=5)
        broken_slab("slab_s", (-4.0, 10.4, 0.6), 1.9, 1.3, 0.17, (0.35, -0.25, 0.3), MAT["conc"], 343, MAT["rust2"], 0.3)

    def station(self):
        street.station(self.G, self.K, self.MAT, self.BAGS, self.R, self.fire, self.obst, self.tuft)

    def clutter(self, z, n=420, y0=-6.4, y1=6.2, mats=None):
        """Kırıntı, kâğıt: yürünen bantta seyrek, kenarlarda sık."""
        R, K, MAT = self.R, self.K, self.MAT
        for k in range(n):
            x = R.uniform(1.8, 29)
            y = R.choice((R.uniform(-6.6, -5.0), R.uniform(5.0, 9.0), R.uniform(y0, y1)))
            s = R.choice((0.04, 0.06, 0.08, 0.11, 0.16))
            K.chunk(x, y, z, s, s * R.uniform(0.5, 1), s * 0.5, R.choice(mats or K.chunk_mats), R)
        for k in range(26):
            o = raw_mesh("paper", [(-0.1, -0.14, 0.0), (0.1, -0.14, R.uniform(0, 0.04)), (0.1, 0.14, 0.0), (-0.1, 0.14, R.uniform(0, 0.05))], [(0, 1, 2, 3)], MAT["paper"], ground_coll)
            put(o, R.uniform(2, 29), R.uniform(-6, 8), z + 0.03, R.uniform(0, 6))


def empty(name, x, y, z=0.0, rz=0.0, rx=0.0, ry=0.0, parent=None):
    return camp.anchor(name, x, y, z, rz=rz, rx=rx, ry=ry, parent=parent)


def stencil(body, parent, x, y, z, size, mat, squeeze=1.0, fnt="Oswald.ttf", rot=0.0):
    t = text(body, x, y, z, size, mat, fnt, rot=rot, squeeze=squeeze)
    t.parent = parent
    return t


# ================================================================================================ PERONLAR VE RAYLAR
def rails(G):
    TN, T1, T2, T3, TS = -8.1, -4.6, -0.1, 4.4, 8.7       # hat eksenleri
    CR = [(5.3, 0.3, 1.35, 0.2), (12.9, -2.2, 1.3, 0.16), (19.4, 2.2, 1.6, 0.2), (23.8, -2.8, 1.2, 0.15), (9.2, 2.4, 0.8, 0.1)]
    burn = [(x, y, r * 1.5, 1.0) for (x, y, r, d) in CR] + [(10.0, 8.6, 2.6, 1.0), (10.4, -8.2, 3.2, 0.9), (24.6, -7.8, 2.6, 1.0), (17.0, 9.2, 2.2, 0.8)]
    rubs = [(10.2, -8.4, 3.0, 1.0), (15.0, 11.5, 2.6, 0.8), (27.0, 11.2, 2.4, 0.8)]
    Q = Yard(G, 3107, burn, rubs)
    MAT, C, R, K, m, gm, RX0 = Q.MAT, Q.C, Q.R, Q.K, Q.m, Q.gm, Q.RX0
    L = mat_layered
    mud = {"asset": "brown_mud_02", "size": 2.4, "tint": (0.62, 0.55, 0.48), "scale": 0.35, "lo": 0.56, "hi": 0.72, "cavity": 0.9, "amount": 0.7}
    rustd = {"asset": "dirt", "size": 1.6, "tint": (0.5, 0.29, 0.17), "scale": 0.55, "lo": 0.45, "hi": 0.68, "amount": 0.55}
    leaves = {"asset": "dry_decay_leaves", "size": 1.5, "tint": (0.6, 0.5, 0.4), "scale": 0.6, "lo": 0.62, "hi": 0.7, "cavity": 0.6}
    B = [(m(x), m(y), r, k) for (x, y, r, k) in burn]
    MAT["bed"] = L("gr_bed", ("gravel_stones", 1.3, (0.52, 0.47, 0.42)), [
        {"asset": "gravel_floor_02", "size": 2.2, "tint": (0.4, 0.36, 0.31), "scale": 0.4, "lo": 0.48, "hi": 0.58}, rustd, mud,
        {"asset": "withered_grass", "size": 1.6, "tint": (0.66, 0.6, 0.46), "scale": 0.5, "lo": 0.62, "hi": 0.72, "amount": 0.7}, leaves,
        {"asset": "burned_ground_01", "size": 2.2, "tint": (0.42, 0.39, 0.38), "spots": B, "bump": 0.9}], grime=0.5, puddles=(0.42, 0.63, 0.655))
    MAT["platform"] = L("gr_platform", ("concrete_tiles_02" if has_tex("concrete_tiles_02") else "concrete_pavement_02", 2.4, (1.05, 1.0, 0.93)), [
        {"asset": "cracked_concrete_02", "size": 2.6, "tint": (0.95, 0.92, 0.87), "scale": 0.4, "lo": 0.5, "hi": 0.58, "bump": 1.4},
        {"asset": "dirt", "size": 2.5, "tint": (0.9, 0.84, 0.76), "scale": 0.35, "lo": 0.45, "hi": 0.7, "cavity": 1.0, "amount": 0.55}, leaves,
        {"asset": "concrete_debris", "size": 1.6, "tint": (0.9, 0.88, 0.85), "scale": 0.45, "lo": 0.6, "hi": 0.68, "cavity": 0.4, "bump": 1.6}], grime=0.55, puddles=(0.5, 0.63, 0.65))
    MAT["yel"] = paint_mat("gr_yel", (0.5, 0.33, 0.04), 0.6, 3.0)
    MAT["enamel"] = mat_worn("gr_enamel", (0.03, 0.07, 0.17), amount=0.32, rough=0.4, dust=0.25)
    MAT["bufred"] = mat_worn("gr_bufred", (0.33, 0.03, 0.02), amount=0.4, streak=0.6, rough=0.55, dust=0.25)
    rail_live = mat_worn("gr_rail", (0.11, 0.085, 0.07), ("rusty_metal_02", 0.9, (0.62, 0.45, 0.36)), 0.55, rough=0.5, dust=0.2)
    Q.west()

    # ------------------------------------------------------------------ zemin: baş peron şeridi, balast yatağı
    HEAD = 2.75
    field("head", RX0, HEAD, -9.6, 9.0, 0.05, lambda X, Y: -0.03 + (fbm(X, Y, 0.5, 4, 22) - 0.5) * 0.04 + plates(X, Y, 90, 31, 0.02, RX0, HEAD, -9.6, 9.0, np.clip((fbm(X, Y, 0.4, 3, 61) - 0.45) * 8, 0, 1)), MAT["platform"])
    y = -6.4
    while y < 6.4:                       # baş peronun kenar taşı: parça parça
        if R.random() < 0.88:
            raw_box(HEAD + 0.08, y + 0.5, -0.16, 0.3, 0.96, 0.17 + R.uniform(-0.04, 0.02), MAT["curb"], rz=R.uniform(-0.05, 0.05), ry=R.uniform(-0.05, 0.03), bev=0.02, coll=ground_coll)
        y += 1.0
    TR = (TN, T1, T2, T3, TS)

    def bed(X, Y):
        z = -0.075 + (fbm(X, Y, 0.35, 4, 3) - 0.5) * 0.05 + (fbm(X, Y, 6.0, 3, 8) - 0.5) * 0.025
        for t in TR:
            z -= 0.045 * np.exp(-((Y - t) / 1.15) ** 4)      # travers araları: taş yatağı biraz çökük
        return z + craters(X, Y, CR)
    field("bed", HEAD, XE, -9.75, 10.2, 0.05, bed, MAT["bed"])

    def ground(x, y):
        return float(bed(np.array([[x]]), np.array([[y]]))[0, 0])

    # ------------------------------------------------------------------ hatlar
    def sw(x):                           # makas: T3'ten T2'ye geçiş eğrisi
        t = min(1.0, max(0.0, (x - 16.6) / 9.6))
        return T3 + (T2 - T3) * (t * t * (3 - 2 * t))

    def track(ty, x0, x1, seed, miss=0.05, rust=False, gone=()):
        rs = random.Random(seed)
        f = ty if callable(ty) else (lambda x: ty)
        gs = Geo("sleepers", C["sleeper"], bevel=0.018, coll=ground_coll)
        gp = Geo("plates", C["rust_dk"], coll=ground_coll)
        x = x0 + 0.2
        while x < x1:
            if rs.random() > miss and not any(a < x < b for (a, b) in gone):
                c = f(x)
                crat = min(math.hypot(x - cx, c - cy) / r for (cx, cy, r, d) in CR)
                if crat > 1.0 or rs.random() < 0.35:
                    a = rs.gauss(0, 0.015) + (0 if crat > 1.0 else rs.uniform(-0.5, 0.5))
                    gs.box(x + rs.gauss(0, 0.012), c + rs.gauss(0, 0.03), -0.105 + rs.gauss(0, 0.008) - (0.06 if crat < 1 else 0), 0.25, 2.4 + rs.uniform(-0.1, 0.1), 0.15, a)
                    if crat > 1.0:
                        for s in (-0.75, 0.75):
                            gp.box(x, c + s, -0.04, 0.17, 0.27, 0.018)
                            for q in (-0.1, 0.1):
                                gp.cyl((x + 0.03, c + s + q, -0.04), (x + 0.03, c + s + q, 0.0), 0.016, n=6)
            x += 0.6
        gs.flush(); gp.flush()
        gr = Geo("rails", C["rust"] if rust else rail_live, coll=ground_coll)
        cuts = [x0] + [c for g_ in gone for c in g_] + [x1]
        for s in (-0.75, 0.75):
            for a, b in zip(cuts[::2], cuts[1::2]):
                camp.rail(gr, a, b, 0.0, -0.035, bend=lambda x, s=s: (f(x) + s + 0.012 * math.sin(x * 0.8 + s), 0))
        gr.flush()
    track(TN, 3.6, XE, 21, 0.08, True)
    track(T1, 3.5, XE, 22)
    track(T2, 6.7, XE, 23, 0.07)
    track(T3, 3.5, XE, 24)
    track(TS, 3.8, XE, 25, 0.1, True)
    track(sw, 16.6, 26.2, 26, 0.55)
    # patlamayla kıvrılmış raylar: orta hattın ucu
    for (s, h, dy) in ((-0.75, 0.85, -0.35), (0.75, 0.42, 0.3)):
        g = Geo("rail_bent", C["rust"], coll=ground_coll)
        camp.rail(g, 4.1, 6.75, 0.0, -0.035, bend=lambda x, s=s, h=h, dy=dy: (T2 + s + dy * ((6.75 - x) / 2.65) ** 2, h * ((6.75 - x) / 2.65) ** 2.2))
        g.flush()
    # makas kolu, alçak işaret feneri
    g = Geo("lever", C["rust_dk"], bevel=0.008)
    g.box(16.9, T3 + 1.75, 0.05, 0.5, 0.3, 0.14); g.cyl((16.9, T3 + 1.75, 0.1), (17.15, T3 + 1.75, 0.95), 0.028, n=8); g.use(C["iron"]).ball((17.02, T3 + 1.75, 0.5), 0.13, 10, 6)
    g.flush()
    # balast taşları: tek tek, ray boylarında sık
    stones([(t, 3.2, 30.5, n, w, q) for (t, n, w, q) in ((T1, 9500, 1.25, 3.5), (T2, 9500, 1.3, 6.7), (T3, 9500, 1.25, 3.5), (TN, 5000, 1.0, 3.6), (TS, 5000, 1.0, 3.8))], ground, CR)
    # tampon takozları: ray ve kalastan, kırmızı kuşaklı
    for (t, x, a, ruined) in ((T1, 3.35, 0.03, False), (T3, 3.35, -0.05, False), (TN, 3.6, 0.0, False), (TS, 3.7, 0.06, True)):
        buffer_stop(Q, x, t, a, ruined)
    Q.obst(3.35, T1, 0.95); Q.obst(3.35, T3, 0.95)

    # ------------------------------------------------------------------ kuzey peronu
    PZ, PY = 0.82, -9.75
    field("platform_n", 2.4, XE, -14.2, PY, 0.07, lambda X, Y: PZ + (fbm(X, Y, 0.5, 4, 41) - 0.5) * 0.04 + plates(X, Y, 240, 42, 0.02, 2.4, XE, -14.2, PY, np.clip((fbm(X, Y, 0.3, 3, 63) - 0.44) * 8, 0, 1)), MAT["platform"])
    ruined_wall("plat_face", 2.4, XE, -0.2, PZ - 0.05, wall_x(PY + 0.02), MAT["brickw"], MAT["pl_grey"], [(R.uniform(3, 30), R.uniform(0.1, 0.6), R.uniform(0.08, 0.22)) for _ in range(12)], (), 65, 0.3, None, peel=0.6)
    ruined_wall("plat_end", -14.2, PY, -0.2, PZ - 0.03, lambda u, v, w: (2.4 + w, u, v), MAT["brickw"], None, (), (), 66, 0.3)
    x = 2.4
    while x < XE:
        if R.random() < 0.93:
            raw_box(x + 0.5, PY - 0.16, PZ - 0.1, 0.97, 0.42, 0.13 + R.uniform(-0.015, 0.015), MAT["curb"], rz=R.uniform(-0.02, 0.02), ry=R.uniform(-0.015, 0.015), bev=0.02, coll=ground_coll)
        x += 1.0
    raw_box(16.5, PY - 0.75, PZ + 0.012, 28.5, 0.14, 0.003, MAT["yel"], coll=ground_coll)
    shed = lambda u: 5.2 + 0.7 * np.sin(u * 0.55) - np.clip(u - 9.0, 0, 3) * 0.9 + np.clip(u - 13.0, 0, 3) * 0.7
    ops = [(3.4 + k * 3.4, 4.7 + k * 3.4, PZ + (0.0 if k % 3 == 1 else 0.9), PZ + 2.6) for k in range(8)]
    ruined_wall("shed", 2.0, XE, PZ, 6.2, wall_x(-13.9), MAT["brickw"], MAT["pl_ochre"], [(R.uniform(3, 30), R.uniform(1.2, 5), R.uniform(0.1, 0.6)) for _ in range(26)], ops, 67, 0.35, shed, peel=0.5)
    raw_box(16.5, -15.6, 0, 30, 0.2, 6, MAT["interior"])
    # sundurma: döküm kolonlar, konsollar, kısmen ayakta duran saçlar
    cols = [4.6, 8.8, 13.0, 17.2, 21.4, 25.6, 29.8]
    g = Geo("canopy", C["green"], bevel=0.01)
    for k, x in enumerate(cols):
        h = 1.7 if k == 1 else 3.7
        lean = 0.35 if k == 1 else 0.0
        g.box(x, -11.3, PZ + 0.14, 0.42, 0.42, 0.28); g.cyl((x, -11.3, PZ + 0.28), (x, -11.3, PZ + 0.6), 0.15, 0.1, 14)
        g.cyl((x, -11.3, PZ + 0.55), (x + lean, -11.3, PZ + h), 0.095, 0.08, 14)
        g.lathe((x, -11.3, PZ + 1.0), (0, 0, 1), [(0, 0.1), (0.03, 0.14), (0.07, 0.14), (0.1, 0.1)], 14)
        if k != 1:
            for s in (-1, 1):
                g.tube([(x, -11.3, PZ + 2.7), (x, -11.3 + s * 0.35, PZ + 3.25), (x, -11.3 + s * 1.3, PZ + 3.62)], 0.04, 8)
                g.beam((x, -11.3, PZ + 3.68), (x, -11.3 + s * 1.7, PZ + 3.75), 0.08, 0.12)
    g.beam((13.0, -11.3, PZ + 3.7), (XE, -11.3, PZ + 3.7), 0.12, 0.2); g.beam((2.4, -11.3, PZ + 3.7), (6.9, -11.3, PZ + 3.35), 0.12, 0.2)
    g.flush()
    for k in range(11):
        x = 13.4 + k * 1.62
        if k in (3, 8):
            continue
        s = Geo("canopy_sheet", C[R.choice(("corr_a", "corr_b", "corr_b"))], sharp=60)
        camp.corr_sheet(s, (x, -13.1, PZ + 3.82 + R.uniform(-0.02, 0.02)), (1, 0, R.gauss(0, 0.02)), (0, 1, -0.02), 1.6, R.uniform(2.7, 3.5), rs=R, torn=0.35, bend=-0.12)
        s.flush(solid=0.003)
    for (x, y) in ((4.6, -11.3), (17.2, -11.3), (25.6, -11.3)):
        gm("caged_hanging_light", x, y + 0.75, PZ + 2.95, rot=0.0, ground=False)
    Q.lamp(4.6, -10.4, PZ + 2.6, 520); Q.lamp(17.2, -10.4, PZ + 2.8, 380); Q.lamp(25.6, -10.4, PZ + 2.8, 420)
    # çökmüş sundurma: hattın üstüne inmiş makaslar, saclar, cam ve moloz
    Q.pile(9.9, -11.0, 2.4, 0.9, 401, n=110, z=PZ - 0.1, squash=(1.1, 0.6), planks=8, rebar=10)
    Q.pile(10.3, -8.6, 2.1, 0.75, 402, n=110, squash=(1.15, 0.6), planks=8, rebar=9)
    g = Geo("fallen", C["green"], bevel=0.008)
    for (a, b) in (((7.2, -12.6, 3.4), (11.0, -7.0, 0.25)), ((9.4, -13.0, 3.3), (12.9, -7.2, 0.35))):
        a, b = Vector(a), Vector(b); up = Vector((0, 0, 0.42))
        g.beam(a, b, 0.07, 0.09); g.beam(a + up, b + up, 0.07, 0.09)
        for j in range(9):
            t, t2 = j / 9, (j + 0.5) / 9
            g.beam(a.lerp(b, t), a.lerp(b, t2) + up, 0.035, 0.035); g.beam(a.lerp(b, t2) + up, a.lerp(b, (j + 1) / 9), 0.035, 0.035)
    g.flush()
    for (org, ux, uy, w, h, mt) in (((7.6, -12.2, 3.0), (1, 0.1, -0.12), (0.45, 1, -0.55), 1.9, 3.8, "corr_b"), ((9.6, -11.6, 2.8), (1, -0.05, 0.1), (0.35, 1, -0.6), 1.7, 3.2, "corr_a"),
                                    ((11.6, -9.4, 0.9), (1, 0.4, 0.05), (-0.3, 1, -0.3), 1.5, 2.2, "corr_b"), ((7.3, -8.4, 0.35), (1, 0.2, 0.12), (-0.2, 1, -0.12), 1.4, 1.5, "corr_b")):
        s = Geo("fallen_sheet", C[mt], sharp=60); camp.corr_sheet(s, org, ux, uy, w, h, rs=R, torn=0.5, bend=0.25); s.flush(solid=0.003)
    for k in range(46):
        x, y = R.uniform(7.2, 13.2), R.uniform(-8.4, -6.5); a = R.uniform(0, 6.3); s = R.uniform(0.06, 0.22)
        raw_mesh("shard", [(x, y, 0.02), (x + s * math.cos(a), y + s * math.sin(a), 0.03), (x + s * math.cos(a + 1.1), y + s * math.sin(a + 1.1), 0.05)], [(0, 1, 2)], MAT["shard"])
    # tabela, bank, bavul, saat
    e = empty("sign", 6.2, -10.35, PZ)
    g = Geo("sign_p", C["iron"], parent=e)
    for s in (-1, 1):
        g.cyl((s * 1.0, 0, 0), (s * 1.0, 0, 1.75), 0.04, n=10)
    g.use(MAT["enamel"]).box(0, 0.03, 1.35, 2.5, 0.04, 0.62)
    g.flush()
    stencil("HAYDARPAŞA", e, 0, 0.06, 1.17, 0.46, MAT["pw"], 0.9)
    gm("painted_wooden_bench", 4.0, -12.4, PZ, rot=0.0, ground=False); gm("painted_wooden_bench", 15.0, -12.6, PZ, rot=0.1, ground=False)
    for (n, x, y, z, kw) in (("vintage_suitcase", 4.9, -10.2, PZ, dict(part="^vintage_suitcase_01", tilt=(PI / 2, 0.0), rot=0.4)), ("vintage_suitcase", 7.1, -10.6, PZ, dict(part="^vintage_suitcase_02", tilt=(PI / 2, 0.0), rot=2.1)),
                             ("metal_trash_can", 3.0, -10.4, PZ, dict(rot=0.3)), ("hand_truck", 3.6, -11.2, PZ, dict(rot=1.2)), ("wheelchair_01", 13.9, -10.5, PZ, dict(rot=2.6)),
                             ("cardboard_box_01", 14.6, -10.9, PZ, dict(rot=0.5)), ("korean_public_payphone_01", 7.6, -13.55, PZ + 0.9, dict(rot=0.0))):
        gm(n, x, y, z, ground=False, **kw)
    text("PERON 1", 5.7, -13.84, PZ + 2.75, 0.5, MAT["pk"]); text("X", 12.2, -13.84, PZ + 1.0, 1.1, MAT["pr"], "PermanentMarker-Regular.ttf")
    text("GELMEYİN", 9.0, PY + 0.06, 0.12, 0.5, MAT["pr"], "PermanentMarker-Regular.ttf", rot=0.03)

    # ------------------------------------------------------------------ terk edilmiş katar (kuzey hattı): ekspres vagonu, yanık vagon, devrik yük vagonu
    e = empty("express", 17.3, TN, 0.11, rx=0.03)
    CC = dict(C); CC["warm"] = MAT["win_warm"]
    inf = stock.coach(CC, 7.4, parent=e, seed=31, win="glass", mat_lo=C["blue"], mat_hi=C["white"])
    stock.roof(CC, 7.4, inf["W"], inf["zt"], inf["rise"], C["felt"], parent=e, seed=32, holes=[(1.4, 0.4, 0.9, 0.3), (-2.0, -0.2, 0.6, 0.15)])
    stencil("ANKARA EKSPRESİ", e, 0.55, inf["f"] + 0.03, 1.3, 0.3, MAT["pw"])
    stencil("AÇMA", e, -1.9, inf["f"] + 0.05, 1.2, 0.72, MAT["pr"], fnt="PermanentMarker-Regular.ttf", rot=0.08)
    G["LIGHTS"].append((m(18.4), m(TN + 0.5), m(2.4), (1.0, 0.42, 0.14), 420, "fire"))
    for k in range(5):
        Q.obst(14.6 + k * 1.5, TN + 0.9, 1.25)
    e = empty("tipped", 25.2, TN + 0.25, 0.1, rz=0.1, rx=0.2)
    CC = dict(C)
    inf = stock.freight(CC, 6.0, parent=e, seed=33, opening=1.8, door_shift=1.4, mark="TCDD")
    stock.roof(CC, 6.0, inf["W"], inf["zt"], inf["rise"], C["corr_b"], parent=e, seed=34, seams=0.75, vents=0, holes=[(0.8, 0.3, 0.8, 0.12)])
    for k in range(4):
        Q.obst(23.0 + k * 1.5, TN + 1.1, 1.3)
    for k in range(9):                   # açık kapıdan dökülen çuval ve kasalar
        gm(R.choice(("cement_bag", "compost_bags", "cardboard_box_01", "wooden_crate_01")), 24.4 + R.uniform(-1.2, 1.4), TN + 1.9 + R.uniform(-0.2, 0.7), 0.0, rot=R.uniform(0, 6), ground=False)
    Q.fire(26.6, TN + 0.9, 1.6, 0.9, 1500, 0.6)

    # su cenderesi (lokomotiflere su veren kollu boru)
    g = Geo("crane_w", C["green"], bevel=0.01)
    g.box(5.2, -6.45, 0.08, 0.7, 0.7, 0.3); g.cyl((5.2, -6.45, 0.2), (5.2, -6.45, 2.7), 0.13, 0.11, 16)
    for zz in (0.35, 1.3, 2.45):
        g.lathe((5.2, -6.45, zz), (0, 0, 1), [(0, 0.13), (0.02, 0.2), (0.07, 0.2), (0.09, 0.13)], 16)
    g.lathe((5.2, -6.45, 2.7), (0, 0, 1), [(0, 0.11), (0.05, 0.2), (0.25, 0.2), (0.34, 0.02)], 16)
    g.tube([(5.2, -6.45, 2.82), (6.0, -6.7, 2.88), (6.9, -7.0, 2.8), (7.05, -7.05, 2.45)], 0.085, 10); g.beam((5.2, -6.45, 3.1), (6.6, -6.9, 2.88), 0.03, 0.03)
    g.use(C["canvas2"]).tube([(7.05, -7.05, 2.45), (7.07, -7.04, 1.9), (7.12, -7.1, 1.35)], 0.1, 10)
    g.flush()
    g = Geo("wheel_w", C["redp"]); g.lathe((5.2, -6.22, 1.1), (0, 1, 0), [(0, 0.2), (0.025, 0.225), (0.05, 0.2), (0.025, 0.175), (0, 0.2)], 20, close=False); g.beam((5.0, -6.2, 1.1), (5.4, -6.2, 1.1), 0.025, 0.025); g.beam((5.2, -6.2, 0.9), (5.2, -6.2, 1.3), 0.025, 0.025); g.flush()
    Q.obst(5.2, -6.45, 0.45)
    # el drezini: raydan çıkmış, devrik
    drezin(Q, 21.2, 5.75, 0.35)
    Q.obst(21.2, 5.75, 0.95)
    parts.make_lamp(m(13.0), m(-6.35), lit=True, cold=False, arms=2, broken=True)

    # ------------------------------------------------------------------ önde: güney hattı, boş platform vagon, ikinci peronun alçak kenarı
    e = empty("flat", 10.4, TS + 0.1, 0.08, rz=-0.02)
    stock.underframe(C, 6.6, parent=e)
    g = Geo("flat_deck", C["wood_dk"], bevel=0.008, parent=e)
    for k in range(36):
        if R.random() < 0.9:
            g.box(-3.25 + k * 0.185, R.uniform(-0.03, 0.03), 1.05, 0.17, 2.5, 0.05, R.gauss(0, 0.01))
    g.flush()
    Q.fire(9.4, TS, 1.12, 0.85, 1900, 0.8); Q.fire(10.6, TS - 0.3, 1.1, 0.55, 0)
    for k in range(7):
        o = raw_box(9.8 + R.uniform(-1.3, 1.3), TS + R.uniform(-0.6, 0.6), 1.08 + 0.05 * (k % 3), R.uniform(0.7, 1.5), 0.16, 0.06, MAT["carcass"], rz=R.uniform(0, 3))
    for k in range(4):
        Q.obst(8.2 + k * 1.5, TS - 0.1, 1.35)
    PZ2, PY2 = 0.5, 10.25
    field("platform_s", 6.4, XE, PY2, 13.4, 0.07, lambda X, Y: PZ2 + (fbm(X, Y, 0.5, 4, 43) - 0.5) * 0.05 + plates(X, Y, 200, 44, 0.03, 6.4, XE, PY2, 13.4, np.clip((fbm(X, Y, 0.3, 3, 64) - 0.42) * 8, 0, 1)) - 0.4 * np.clip(1 - np.hypot(X - 15.5, (Y - 10.6) * 1.2) / 1.6, 0, 1), MAT["platform"])
    ruined_wall("plat2_end", PY2, 13.4, -0.2, PZ2 - 0.02, lambda u, v, w: (6.4 + w, u, v), MAT["brickw"], None, (), (), 68, 0.3)
    x = 6.4
    while x < XE:
        if R.random() < 0.8 and not 14.2 < x < 16.4:
            raw_box(x + 0.5, PY2 + 0.18, PZ2 - 0.09, 0.96, 0.4, 0.12 + R.uniform(-0.02, 0.02), MAT["curb"], rz=R.uniform(-0.04, 0.04), ry=R.uniform(-0.03, 0.03), bev=0.02, coll=ground_coll)
        x += 1.0
    g = Geo("stubs", C["green"], bevel=0.01)
    for k, x in enumerate((8.4, 12.6, 19.4, 23.6, 27.8)):
        h = (0.9, 0.45, 1.1, 0.6, 0.8)[k]
        g.box(x, 11.7, PZ2 + 0.12, 0.42, 0.42, 0.26); g.cyl((x, 11.7, PZ2 + 0.2), (x + 0.1, 11.7, PZ2 + h), 0.1, 0.09, 14)
    g.beam((16.5, 11.2, PZ2 + 0.12), (22.6, 12.4, PZ2 + 0.2), 0.12, 0.18); g.beam((9.0, 12.8, PZ2 + 0.1), (12.4, 11.0, PZ2 + 0.16), 0.1, 0.16)
    g.flush()
    for (org, a, w, h) in (((17.2, 11.4, PZ2 + 0.22), 0.25, 1.6, 1.8), ((20.4, 11.2, PZ2 + 0.2), 0.1, 1.5, 1.6), ((10.6, 11.6, PZ2 + 0.18), -0.4, 1.4, 1.5)):
        s = Geo("stub_sheet", C["corr_b"], sharp=60); camp.corr_sheet(s, org, (math.cos(a), math.sin(a), 0.03), (-math.sin(a), math.cos(a), 0.02), w, h, rs=R, torn=0.5, bend=0.25); s.flush(solid=0.003)
    Q.pile(15.6, 11.3, 1.9, 0.6, 411, n=90, squash=(1.1, 0.7), planks=6, rebar=8)
    Q.pile(26.6, 11.9, 1.7, 0.55, 412, n=60, z=PZ2 - 0.1, squash=(1.2, 0.7), planks=4, rebar=5)
    gm("painted_wooden_bench", 13.2, 12.3, PZ2, rot=3.0, tilt=(0.0, 0.0), ground=False); gm("painted_wooden_bench", 24.8, 11.2, PZ2 + 0.05, rot=2.6, tilt=(1.45, 0.0), ground=False)
    for (n, x, y, z, kw) in (("vintage_suitcase", 7.6, 11.3, PZ2, dict(part="^vintage_suitcase_01", tilt=(PI / 2, 0.0), rot=1.4)), ("vintage_suitcase", 11.6, 10.9, PZ2, dict(part="^vintage_suitcase_02", tilt=(PI / 2, 0.0), rot=0.2)),
                             ("industrial_storage_cart", 18.4, 10.0, 0.0, dict(rot=0.4)), ("metal_trash_can", 21.9, 10.9, PZ2, dict(tilt=(1.5, 0.0), rot=1.0)), ("old_tyre", 23.0, 9.6, 0, dict(tilt=(PI / 2, 0.0))),
                             ("trashbag", 16.9, 9.9, 0, {}), ("trashbag", 6.0, 9.6, 0, {}), ("wooden_crate_01", 5.2, 9.0, 0, dict(rot=0.4)), ("plastic_monobloc_chair_01", 28.0, 10.8, PZ2, dict(rot=0.7, tilt=(1.45, 0.0)))):
        if has_model(n):
            gm(n, x, y, z, ground=False, **kw)
    # sarılı cesetler: baş peronda sıra; kan izleri; ray ve travers istifi
    for k in range(4):
        shroud(4.3 + k * 0.62, 6.75 + 0.04 * k, 1.5 + R.uniform(-0.07, 0.07), MAT["cloth"], 70 + k, 1.7)
    for (x, y, r, a) in ((3.4, 1.3, 0.7, 0.3), (7.6, -2.4, 0.6, 1.1), (8.2, 1.9, 0.75, 0.1), (13.9, 1.6, 0.5, 0.0), (16.4, -2.3, 0.85, 0.4), (17.4, 2.1, 0.55, 2.0)):
        street.blood_stain(x, y, max(ground(x, y), -0.06) + 0.05, r, a, int(x * 10))
    g = Geo("sleeper_stack", C["sleeper"], bevel=0.02)
    for k in range(3):
        for j in range(5 - k):
            if k % 2 == 0:
                g.box(26.6, 6.9 + j * 0.3 - 0.6, 0.05 + k * 0.17, 2.4, 0.24, 0.16, R.gauss(0, 0.03))
            else:
                g.box(25.7 + j * 0.55, 6.9, 0.05 + k * 0.17, 0.24, 2.0, 0.16, R.gauss(0, 0.03))
    g.flush()
    Q.obst(26.6, 6.9, 1.2)
    parts.make_barrel(m(19.0), m(6.9), fire=True)
    g = Geo("loose_rails", C["rust"], coll=ground_coll)
    for (x, y, l_, a) in ((14.6, 6.75, 4.2, 0.05), (15.2, 7.05, 3.6, -0.03)):
        g.T = Matrix.Translation((x, y, -0.03)) @ Matrix.Rotation(a, 4, "Z"); camp.rail(g, -l_ / 2, l_ / 2, 0, 0)
    g.T = None; g.flush()
    Q.clutter(-0.05, 420)
    for k in range(230):                 # travers aralarında, peron dibinde kuru ot
        t = R.choice((TN + 1.6, TS - 1.7, TS + 1.35, T1 - 1.7, T3 + 1.7, T1, T2, T3, 2.2, -2.3, PY + 0.25))
        x = R.uniform(3.2, 30)
        if min(math.hypot(x - cx, t - cy) / r for (cx, cy, r, d) in CR) > 1.0:
            Q.tuft(x, t + R.gauss(0, 0.22), -0.05, 0.62)
    for k in range(60):
        Q.tuft(R.uniform(-15, 30), R.uniform(13.4, 16.5), 0.0, 1.3)
    Q.flare(7.2, -2.6)
    Q.station()


def stones(lines, H, CR):
    """Balast: tek ağda on binlerce taş."""
    rs = np.random.RandomState(8)
    P_ = []
    for (ty, x0, x1, n, wd, x0q) in lines:
        x = rs.uniform(x0, x1, n); y = ty + rs.uniform(-1, 1, n) * wd * (1 + 0.35 * rs.normal(0, 1, n))
        k = np.ones(n, bool)
        for (cx, cy, r, d) in CR:
            k &= np.hypot(x - cx, y - cy) > r * 0.75
        on = (np.abs(((x - x0q - 0.2 + 0.3) % 0.6) - 0.3) < 0.15) & (np.abs(y - ty) < 1.2)      # travers üstü: taşların çoğu yok
        k &= ~on | (rs.uniform(0, 1, n) < 0.16)
        P_.append(np.stack([x[k], y[k]], 1))
    P_ = np.concatenate(P_)
    vs, faces = camp._rock(random.Random(4))
    base = np.array(vs); n = len(P_); sz = rs.uniform(0.04, 0.085, n)
    a, b_ = rs.uniform(0, 6.28, n), rs.uniform(-0.9, 0.9, n)
    v = np.repeat(base[None], n, 0) * rs.uniform(0.75, 1.25, (n, 1, 3)) * sz[:, None, None]
    ca, sa, cb, sb = np.cos(a)[:, None], np.sin(a)[:, None], np.cos(b_)[:, None], np.sin(b_)[:, None]
    X, Y, Z = v[..., 0], v[..., 1], v[..., 2]
    X, Z = X * cb - Z * sb, X * sb + Z * cb
    X, Y = X * ca - Y * sa, X * sa + Y * ca
    Z = Z + (-0.07 + sz * 0.3)[:, None]; X = X + P_[:, :1]; Y = Y + P_[:, 1:]
    vv = np.stack([X, -Y, Z], -1).reshape(-1, 3).astype(np.float32)
    lv, ls, k = [], [], 0
    for f in faces:
        ls.append(k); lv += list(reversed(f)); k += len(f)
    nl, nb = len(lv), len(base)
    me = bpy.data.meshes.new("ballast"); me.vertices.add(len(vv)); me.vertices.foreach_set("co", vv.ravel())
    LL = (np.array(lv)[None] + np.arange(n)[:, None] * nb).ravel().astype(np.int32)
    me.loops.add(len(LL)); me.loops.foreach_set("vertex_index", LL)
    SS = (np.array(ls)[None] + np.arange(n)[:, None] * nl).ravel().astype(np.int32)
    me.polygons.add(len(SS)); me.polygons.foreach_set("loop_start", SS); me.update(calc_edges=True)
    me.materials.append(camp.mat_stones()); new_obj("ballast", me, ground_coll)


def buffer_stop(Q, x, y, a, ruined=False):
    """Eski raydan yapılmış tampon takozu: iki üçgen ayak, kalas kuşak, kırmızı beyaz boya."""
    C, MAT = Q.C, Q.MAT
    e = empty("bufstop", x, y, -0.03, rz=a, ry=0.12 if ruined else 0.0, rx=0.1 if ruined else 0.0)
    g = Geo("bs", C["rust"], bevel=0.01, parent=e)
    for s in (-0.75, 0.75):
        g.beam((0.1, s, 0), (0.1, s, 1.12), 0.1, 0.12, up=(1, 0, 0)); g.beam((-0.62, s, 0), (0.08, s, 0.98), 0.08, 0.1, up=(0, 1, 0)); g.beam((-0.7, s, 0.06), (0.9, s, 0.06), 0.1, 0.12)
    g.use(C["wood_dk"])
    g.box(0.24, 0, 0.86, 0.2, 2.3, 0.3); g.box(0.24, 0, 0.5, 0.14, 1.9, 0.2)
    g.use(MAT["bufred"]).box(0.35, 0, 0.86, 0.02, 2.26, 0.27)
    g.use(C["white"])
    for s in (-0.72, 0, 0.72):
        g.box(0.363, s, 0.86, 0.008, 0.26, 0.27)
    g.use(C["iron"])
    for s in (-0.87, 0.87):
        g.cyl((0.35, s, 0.86), (0.52, s, 0.86), 0.09, n=12); g.cyl((0.52, s, 0.86), (0.56, s, 0.86), 0.19, n=18)
        for zz in (0.78, 0.94):
            g.rivet((0.375, s * 0.86, zz), (1, 0, 0), 0.025)
    g.flush()
    for s in (-0.4, 0.45):
        sandbag(x - 0.55, y + s, -0.02, a + 1.4, Q.BAGS, Q.R)


def drezin(Q, x, y, a):
    """El drezini: tahta tabla, dört teker, tahterevalli kol."""
    C = Q.C
    e = empty("drezin", x, y, 0.02, rz=a, rx=-0.32)
    g = Geo("drezin_g", C["wood"], bevel=0.008, parent=e)
    for k in range(9):
        g.box(-0.95 + k * 0.236, 0, 0.62, 0.22, 1.5, 0.045)
    g.use(C["wood_dk"])
    for s in (-0.55, 0.55):
        g.box(0, s, 0.53, 2.1, 0.1, 0.14)
    g.use(C["iron"])
    for wx in (-0.62, 0.62):
        g.cyl((wx, -0.85, 0.27), (wx, 0.85, 0.27), 0.035, n=10)
    for s in (-0.2, 0.2):
        g.beam((-0.25, s, 0.64), (0, s, 1.4), 0.05, 0.05, up=(0, 1, 0)); g.beam((0.25, s, 0.64), (0, s, 1.4), 0.05, 0.05, up=(0, 1, 0))
    g.cyl((0, -0.25, 1.4), (0, 0.25, 1.4), 0.03, n=8); g.beam((-0.95, 0, 1.15), (0.95, 0, 1.65), 0.05, 0.07)
    for (px, pz) in ((-0.95, 1.15), (0.95, 1.65)):
        g.cyl((px, -0.55, pz), (px, 0.55, pz), 0.022, n=8)
    g.flush()
    g = Geo("drezin_w", C["rust"], parent=e)
    for wx in (-0.62, 0.62):
        for s in (-1, 1):
            stock.spoked_wheel(g, (wx, s * 0.75, 0.27), 0.27, 8, s, width=0.09, mats=(C["rust"], C["rust_dk"]), hub=0.06)
    g.flush()


# ================================================================================================ LİMAN
def harbor(G):
    CR = [(6.2, 2.6, 1.15, 0.16), (13.0, -2.6, 1.4, 0.2), (19.0, 3.4, 1.6, 0.2), (23.6, -1.8, 1.3, 0.17), (9.6, 4.6, 0.7, 0.1)]
    burn = [(x, y, r * 1.55, 1.0) for (x, y, r, d) in CR] + [(9.9, 8.2, 2.4, 1.0), (11.2, -7.4, 2.4, 0.8), (21.8, 9.0, 2.0, 0.9), (26.4, -6.4, 2.2, 0.9)]
    rubs = [(11.0, -8.2, 2.4, 0.8), (15.0, 11.5, 2.6, 0.7), (27.0, 11.2, 2.4, 0.8)]
    Q = Yard(G, 5209, burn, rubs)
    MAT, C, R, K, m, gm, RX0 = Q.MAT, Q.C, Q.R, Q.K, Q.m, Q.gm, Q.RX0
    B = [(m(x), m(y), r, k) for (x, y, r, k) in burn]
    MAT["quay2"] = mat_layered("gr_quay", ("hangar_concrete_floor", 3.4, (1.75, 1.66, 1.52)), [
        {"asset": "cracked_concrete_02", "size": 2.9, "tint": (0.98, 0.95, 0.9), "scale": 0.26, "lo": 0.47, "hi": 0.54, "bump": 1.5},
        {"asset": "concrete_floor_damaged_01", "size": 2.3, "tint": (0.8, 0.77, 0.71), "scale": 0.32, "lo": 0.56, "hi": 0.63},
        {"asset": "gravel_floor_02", "size": 1.7, "tint": (0.62, 0.58, 0.52), "scale": 0.5, "lo": 0.63, "hi": 0.66, "bump": 2.2},
        {"asset": "dirt", "size": 1.8, "tint": (0.52, 0.3, 0.18), "scale": 0.45, "lo": 0.55, "hi": 0.76, "amount": 0.45},
        {"asset": "dirt", "size": 2.5, "tint": (0.9, 0.84, 0.76), "scale": 0.35, "lo": 0.48, "hi": 0.72, "cavity": 1.0, "amount": 0.4},
        {"asset": "concrete_debris", "size": 1.6, "tint": (0.92, 0.9, 0.87), "scale": 0.45, "lo": 0.61, "hi": 0.68, "cavity": 0.4, "bump": 1.6},
        {"asset": "burned_ground_01", "size": 2.2, "tint": (0.42, 0.39, 0.38), "spots": B, "bump": 0.9}], grime=0.45, puddles=(0.34, 0.60, 0.625),
        cracks=[(0.35, 0.02, 0.4), (1.5, 0.01, 0.5), (4.6, 0.006, 0.56)])
    con = lambda nm, c, am=0.42: mat_worn("gr_con_" + nm, c, ("rusty_metal_02", 1.2, (0.7, 0.5, 0.4)), am, streak=0.85, rough=0.55, dust=0.3)
    CON = {"red": con("red", (0.25, 0.04, 0.025)), "blue": con("blue", (0.03, 0.085, 0.19)), "green": con("green", (0.035, 0.12, 0.075)), "orange": con("orange", (0.36, 0.12, 0.02), 0.46),
           "white": con("white", (0.46, 0.45, 0.42), 0.34), "grey": con("grey", (0.15, 0.16, 0.165), 0.45), "yellow": con("yellow", (0.5, 0.31, 0.025), 0.36)}
    MAT["yel"] = paint_mat("gr_yel", (0.52, 0.34, 0.03), 0.55, 2.4)
    MAT["net"] = mat_cloth("gr_net", (0.045, 0.1, 0.085), "hessian_380", 0.18, dirt=0.5, folds=1.0)
    MAT["ropeh"] = mat_cloth("gr_rope", (0.3, 0.24, 0.14), "hessian_230", 0.12, dirt=0.5, folds=0.4)
    Q.west()

    # ------------------------------------------------------------------ rıhtım betonu: dökme plakalar, derzler, gömülü vinç rayı
    SL = 4.0

    def slab(X, Y):
        i, j = np.floor((X - RX0) / SL), np.floor((Y + 9.6) / SL)
        h = np.sin(i * 12.9 + j * 78.2) * 43758.5; h = h - np.floor(h)
        g_ = np.sin(i * 39.3 + j * 11.1) * 24634.6; g_ = g_ - np.floor(g_)
        fx, fy = (X - RX0) / SL - i, (Y + 9.6) / SL - j
        d = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) * SL
        z = (h - 0.5) * 0.035 + (g_ - 0.5) * 0.03 * (fx - 0.5) + (h - 0.5) * 0.03 * (fy - 0.5)
        return z - 0.035 * np.clip(1 - d / 0.035, 0, 1)

    def quay(X, Y):
        z = -0.03 + slab(X, Y) + (fbm(X, Y, 0.4, 4, 3) - 0.5) * 0.03 + (fbm(X, Y, 6.0, 3, 8) - 0.5) * 0.008
        z = z + plates(X, Y, 420, 5, 0.028, RX0, XE, -9.6, 9.2, np.clip((fbm(X, Y, 0.24, 3, 77) - 0.53) * 9, 0, 1))
        for t in (-5.75, 6.05):          # ray kanalı
            z = z - 0.06 * np.clip(1 - np.abs(Y - t) / 0.09, 0, 1) ** 0.3
        return z + craters(X, Y, CR)
    field("quay", RX0, XE, -9.6, 9.3, 0.05, quay, MAT["quay2"])
    g = Geo("crane_rail", camp.mat_rail(), coll=ground_coll)
    for t in (-5.75, 6.05):
        g.box((RX0 + XE) / 2 + 0.3, t, -0.05, XE - RX0 - 0.6, 0.07, 0.08)
    g.flush()

    def hazard(x0, x1, y, w=0.34):       # sarı siyah uyarı şeridi
        x = x0
        while x < x1:
            if R.random() < 0.86:
                raw_mesh("haz", [(x, y - w / 2, 0.006), (x + 0.3, y - w / 2, 0.006), (x + 0.3 + w, y + w / 2, 0.006), (x + w, y + w / 2, 0.006)], [(0, 1, 2, 3)], MAT["yel"], ground_coll)
            x += 0.6
    hazard(2.4, 30, -5.25); hazard(2.4, 30, 5.55)
    for (a, b, c, d) in ((8.0, -3.6, 8.0, 3.9), (16.0, -3.6, 16.0, 3.9), (24.0, -3.6, 24.0, 3.9)):
        raw_box((a + c) / 2, (b + d) / 2, 0.004, 0.13, d - b, 0.003, MAT["road_paint"], coll=ground_coll)
    for (t, x, y) in (("C-07", 11.6, 1.2), ("C-08", 19.8, -0.6)):
        text(t, x, y, 0.006, 1.7, MAT["road_paint"], face="z", rot=0.0, squeeze=0.9)
    for (x, y) in ((4.4, -1.6), (4.4, 1.2)):
        raw_mesh("arrow", [(x + 1.2, y - 0.1, 0.006), (x + 0.3, y - 0.1, 0.006), (x + 0.3, y - 0.32, 0.006), (x - 0.4, y, 0.006), (x + 0.3, y + 0.32, 0.006), (x + 0.3, y + 0.1, 0.006), (x + 1.2, y + 0.1, 0.006)], [tuple(range(7))], MAT["road_paint"], ground_coll)

    # ------------------------------------------------------------------ kuzey: konteyner duvarı
    H20, W2 = 2.59, 2.44

    def box20(x, y, z, colr, rz=0.0, L=6.06, seed=1, doors=(None, None), label="", num="", tilt=(0.0, 0.0), logo=0.62, dents=3):
        e = camp.container(x, y, W2, L, H20, CON[colr], doors=doors, z=z, rz=PI / 2 + rz, seed=seed, name="con%d" % seed, dents=dents)
        if tilt != (0.0, 0.0):
            e.rotation_euler = (Matrix.Rotation(-(PI / 2 + rz), 3, "Z") @ Matrix.Rotation(tilt[0], 3, "Y") @ Matrix.Rotation(tilt[1], 3, "X")).to_euler()
        # yazılar izleyiciye bakan uzun yüzde (kutunun +x yüzü, rz=90 dönünce +y olur)
        for (t, off, zz, sz, mt) in ((label, 0.0, 1.0, logo, MAT["pw"]), (num, -L / 2 + 1.35, 2.14, 0.2, MAT["pw"])):
            if t:
                o = text(t, 0, 0, 0, sz, mt, squeeze=0.95)
                o.parent = e; o.location = (W2 / 2 + 0.006, off, zz); o.rotation_euler = (PI / 2, 0, PI / 2)
        return e
    YC = -8.15
    box20(6.35, YC, 0.0, "blue", 0.0, 6.06, 11, label="MARMARA", num="MRMU 204817 3", doors=(None, 0.9))
    box20(6.9, YC - 0.12, H20, "orange", -0.035, 6.06, 12, label="DENİZYOLU", num="DNZU 881204 6")
    box20(25.9, YC + 0.1, 0.0, "green", 0.02, 6.06, 13, label="BOĞAZ HATTI", num="BGZU 330915 1", logo=0.55)
    box20(26.4, YC - 0.1, H20, "red", 0.05, 6.06, 14, label="MARMARA", num="MRMU 204822 9")
    for (k, (x, colr, lab)) in enumerate(((5.2, "grey", ""), (11.4, "red", "ANADOLU"), (17.6, "white", "SOĞUK ZİNCİR"), (23.8, "blue", "MARMARA"), (30.0, "orange", ""))):
        box20(x, -12.0, 0.0, colr, 0.0, 6.06, 30 + k, label=lab)
        if k != 1:
            box20(x + 0.3, -12.0, H20, ("green", "", "blue", "grey", "white")[k], 0.02, 6.06, 40 + k, label=("", "", "DENİZYOLU", "", "")[k])
    # devrilmiş konteyner: istiften kaymış, kapısı açılmış, yükü dökülmüş
    e = box20(12.0, -9.0, 0.62, "yellow", 0.22, 6.06, 15, label="ANADOLU", num="ANDU 517730 2", doors=(2.0, 1.2), tilt=(0.0, 0.42), dents=6)
    Q.pile(11.4, -7.7, 1.7, 0.5, 421, n=70, squash=(1.3, 0.6), planks=6, rebar=2)
    for k in range(15):
        gm(R.choice(("cement_bag", "compost_bags", "cardboard_box_01", "wooden_crate_01", "wooden_crate_02", "plastic_crate_01")), 9.7 + R.uniform(-0.5, 3.6), -6.75 + R.uniform(-0.7, 0.5), 0.0, rot=R.uniform(0, 6), ground=False)
    for (x, r) in ((3.9, 1.3), (5.6, 1.3), (7.3, 1.3), (8.9, 1.2), (10.4, 1.0), (12.0, 1.0), (13.4, 0.9), (23.6, 1.3), (25.3, 1.3), (27.0, 1.3), (28.6, 1.3)):
        Q.obst(x, -7.6, r)
    text("GİRME", 5.4, YC + W2 / 2 + 0.05, 0.35, 0.72, MAT["pr"], "PermanentMarker-Regular.ttf", rot=0.05)
    text("X", 27.6, YC + 0.1 + W2 / 2 + 0.06, 0.5, 1.3, MAT["pr"], "PermanentMarker-Regular.ttf")
    # portal vinç ayağı: kutu kiriş, merdiven, projektör
    g = Geo("gantry", CON["yellow"], bevel=0.02)
    for (x, dx) in ((13.9, 0.5), (15.6, -0.5)):
        g.beam((x, -10.05, 0.55), (x + dx * 0.4, -10.05, 7.6), 0.55, 0.62, up=(0, 1, 0))
        g.box(x, -10.05, 0.42, 1.0, 0.7, 0.5)
    g.box(14.75, -10.05, 0.8, 3.0, 0.5, 0.42); g.box(14.75, -10.05, 3.6, 1.6, 0.4, 0.4); g.beam((14.05, -10.05, 1.0), (15.45, -10.05, 3.5), 0.14, 0.14); g.beam((15.45, -10.05, 1.0), (14.05, -10.05, 3.5), 0.14, 0.14)
    g.use(C["rust_dk"])
    for x in (13.55, 14.2, 15.3, 15.95):
        g.cyl((x, -10.3, 0.22), (x, -9.8, 0.22), 0.22, n=20)
    for s in (-0.2, 0.2):
        g.cyl((13.95 + s, -9.66, 0.7), (14.15 + s, -9.66, 6.8), 0.022, n=8)
    for k in range(20):
        g.cyl((13.76 + k * 0.01, -9.66, 0.9 + k * 0.3), (14.16 + k * 0.01, -9.66, 0.9 + k * 0.3), 0.014, n=6)
    g.flush()
    g = Geo("floodh", C["iron"], bevel=0.01); g.box(14.75, -9.7, 4.0, 0.7, 0.24, 0.34); g.use(MAT["flood"]).box(14.75, -9.56, 3.98, 0.6, 0.02, 0.26); g.flush()
    G["CRANE"] = (14.75, -9.4, 4.0)
    Q.lamp(14.75, -9.4, 3.95, 260, (0.86, 0.93, 1.0), 1.2)

    # ------------------------------------------------------------------ kızakta balıkçı teknesi
    boat(Q, 19.1, -7.55, 0.05)
    for k in range(5):
        Q.obst(16.2 + k * 1.45, -7.0, 1.2)

    # ------------------------------------------------------------------ sahada: forklift, palet, varil, makara
    forklift(Q, 14.6, 7.35, 2.75, CON["yellow"])
    Q.obst(14.6, 7.35, 1.2)
    g = Geo("pallets", C["plank"], bevel=0.006)
    for k in range(5):
        camp.pallet(g, 17.6 + R.uniform(-0.05, 0.05), 7.9 + R.uniform(-0.05, 0.05), 0.0 + k * 0.125, 0.3 + R.uniform(-0.1, 0.1))
    camp.pallet(g, 12.4, 8.3, 0.0, 1.0); camp.pallet(g, 5.6, 7.5, 0.0, 0.2)
    g.flush()
    Q.obst(17.6, 7.9, 0.8)
    for (n, x, y, kw) in (("barrel_03", 9.3, 8.1, dict(rot=1.0)), ("Barrel_02", 10.0, 8.5, dict(rot=0.3)), ("barrel_03", 10.5, 7.95, dict(rot=2.2)), ("barrel_03", 9.8, 7.75, dict(rot=0.0, tilt=(1.5, 0.0))),
                          ("Barrel_02", 24.2, 7.4, dict(rot=1.3, tilt=(1.5, 0.0))), ("Barrel_01", 25.0, 7.9, dict(rot=0.0))):
        gm(n, x, y, 0.0, ground=False, **kw)
    Q.fire(9.9, 8.1, 0.85, 1.05, 2200, 0.8); Q.fire(9.3, 7.9, 0.4, 0.6, 0); Q.fire(11.4, -7.3, 0.35, 0.6, 520, 0.5)
    Q.obst(9.9, 8.1, 1.15); Q.obst(24.5, 7.6, 0.9)
    parts.make_barrel(m(21.2), m(7.3), fire=True)
    # halat makarası
    g = Geo("reel", C["wood_dk"], bevel=0.01)
    for s in (-0.4, 0.4):
        g.cyl((27.4, 7.6 + s - 0.04, 0.75), (27.4, 7.6 + s + 0.04, 0.75), 0.75, n=30)
    g.use(MAT["ropeh"]).lathe((27.4, 7.24, 0.75), (0, 1, 0), [(0.06 * k, 0.52 + 0.02 * (k % 2)) for k in range(13)], 28, close=False)
    g.flush(); Q.obst(27.4, 7.6, 0.85)

    # ------------------------------------------------------------------ önde: babalar, halatlar, tetrapod, ağ, şamandıra, sandal, çapa
    for (x, y) in ((4.6, 8.9), (13.2, 9.0), (20.0, 9.0), (28.2, 9.0)):
        bollard(Q, x, y)
    for pts in ([(4.6, 8.9, 0.4), (5.4, 9.2, 0.06), (6.6, 8.7, 0.05), (7.6, 9.3, 0.05), (8.2, 10.4, 0.2)], [(13.2, 9.0, 0.4), (13.9, 9.3, 0.06), (15.2, 9.1, 0.05), (16.2, 9.9, 0.05), (17.4, 9.4, 0.05)], [(20.0, 9.0, 0.42), (20.6, 9.5, 0.06), (21.6, 9.0, 0.05), (22.4, 9.6, 0.05)]):
        tube("mooring", pts, 0.045, MAT["ropeh"])
    for (x, y) in ((16.6, 9.5), (6.9, 9.2)):          # kangal halat
        tube("coil", [(x + (0.36 - 0.02 * (k % 7)) * math.cos(k * 0.6), y + (0.36 - 0.02 * (k % 7)) * math.sin(k * 0.6), 0.05 + 0.006 * k) for k in range(46)], 0.04, MAT["ropeh"])
    rs = random.Random(17)
    for (x, y, z, s) in ((8.6, 11.9, 0.1, 1.0), (10.3, 12.4, 0.05, 1.05), (9.5, 11.0, 0.0, 0.85), (11.8, 11.6, 0.05, 0.95), (13.4, 12.3, 0.05, 1.0), (22.6, 11.6, 0.05, 1.0), (24.2, 12.2, 0.1, 1.1), (25.6, 11.4, 0.0, 0.9), (27.2, 12.1, 0.05, 1.0), (17.4, 12.6, 0.0, 0.95)):
        tetrapod(Q, x, y, z, s, rs)
    dinghy(Q, 19.4, 10.9, 0.35)
    netpile(Q, 15.4, 10.6, 1.25, 0.55, 3); netpile(Q, 22.9, 9.7, 0.85, 0.38, 4)
    anchor_big(Q, 6.0, 10.0, 0.5)
    for (n, x, y, z, kw) in (("ocean_buoy", 26.9, 9.7, 0.0, dict(rot=0.5, tilt=(1.2, 0.0), scale=0.6)), ("lifebuoy", 18.2, 9.6, 0.05, dict(rot=0.4)), ("life_jacket", 21.2, 10.0, 0.0, dict(rot=1.0)),
                             ("plastic_crate_01", 12.0, 9.5, 0, dict(rot=0.2)), ("plastic_crate_02", 12.6, 9.8, 0, dict(rot=1.1)), ("plastic_crate_03", 11.5, 9.9, 0, dict(rot=0.6)), ("wicker_basket_01", 13.9, 9.9, 0, dict(rot=0.0)),
                             ("wooden_barrels_01", 24.6, 9.3, 0, dict(rot=0.3)), ("old_tyre", 5.4, 9.5, 0, dict(tilt=(PI / 2, 0.0))), ("old_tyre", 10.6, 9.6, 0, dict(tilt=(PI / 2, 0.0))), ("old_tyre", 25.6, 9.9, 0, dict(tilt=(PI / 2, 0.0))),
                             ("rock_09", 18.9, 12.4, 0, dict(rot=0.4)), ("trashbag", 7.7, 9.8, 0, {}), ("trashbag", 23.9, 8.9, 0, {}), ("metal_trash_can", 2.9, 7.6, 0, dict(rot=0.7)), ("root_cluster_01", 29.2, 12.0, 0, dict(rot=1.0))):
        if has_model(n):
            gm(n, x, y, z, ground=False, **kw)
    for k in range(4):
        shroud(3.6 + k * 0.62, 7.05 + 0.05 * k, 1.5 + R.uniform(-0.07, 0.07), MAT["tarpb"], 70 + k, 1.7)
    for (x, y, r, a) in ((2.9, 1.4, 0.72, 0.3), (5.6, -2.4, 0.6, 1.1), (8.9, 1.5, 0.8, 0.1), (11.2, -0.9, 0.5, 0.0), (15.2, 1.6, 0.9, 0.4), (17.6, -3.0, 0.6, 2.0)):
        street.blood_stain(x, y, 0.03, r, a, int(x * 10) + 3)
    Q.clutter(0.0, 330, mats=[MAT["conc"], MAT["chunk"], MAT["chunk2"], MAT["rust2"]])
    for (cx, cy, r, d) in CR:
        for k in range(24):
            a, q = R.uniform(0, 6.28), r * R.uniform(0.95, 1.8); s = R.uniform(0.07, 0.24)
            K.chunk(cx + math.cos(a) * q, cy + math.sin(a) * q, 0.0, s, s * R.uniform(0.6, 1), s * 0.4, MAT["conc"], R)
    for k in range(70):                  # derzlerde ot
        x = R.uniform(2.6, 29)
        Q.tuft(x, R.choice((-9.4, -5.6, -5.6, 6.2, 9.2, 9.3)) + R.gauss(0, 0.1), 0.0, 0.6)
    for k in range(110):
        Q.tuft(R.uniform(-15, 30), R.uniform(9.9, 15.0), 0.0, 1.2)
    Q.flare(7.2, -3.0)
    Q.station()


def bollard(Q, x, y):
    g = Geo("bollard", Q.C["iron"], bevel=0.01)
    g.box(x, y, 0.03, 0.72, 0.72, 0.07)
    g.lathe((x, y, 0.05), (0, 0, 1), [(0, 0.3), (0.06, 0.23), (0.2, 0.19), (0.34, 0.2), (0.4, 0.3), (0.47, 0.33), (0.54, 0.29), (0.58, 0.12), (0.59, 0.0)], 24)
    for (a, b) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        g.cyl((x + a * 0.28, y + b * 0.28, 0.05), (x + a * 0.28, y + b * 0.28, 0.1), 0.035, n=6)
    g.flush()


def tetrapod(Q, x, y, z, s, rs):
    """Dalgakıran betonu: dört bacak."""
    g = Geo("tetrapod", Q.MAT["conc"], bevel=0.03)
    A = Matrix.Rotation(rs.uniform(0, 6.3), 3, "Z") @ Matrix.Rotation(rs.choice((0.0, 0.25, 1.9)) + rs.uniform(-0.12, 0.12), 3, "X")
    c = Vector((x, y, z + 0.42 * s))
    for d in ((0, 0, 1), (0.943, 0, -0.333), (-0.471, 0.816, -0.333), (-0.471, -0.816, -0.333)):
        v = A @ Vector(d)
        g.cyl(c - v * 0.12 * s, c + v * 0.78 * s, 0.33 * s, 0.2 * s, 18)
    g.flush()


def netpile(Q, x, y, r, h, seed):
    """Yığılmış balık ağı ve mantar yüzdürücüler."""
    N = 70
    U, V = np.meshgrid(np.linspace(-1, 1, N), np.linspace(-1, 1, N), indexing="ij")
    d = np.hypot(U, V) + (fbm(U * 2, V * 2, 1.0, 3, seed) - 0.5) * 0.5
    Z = h * np.clip(1 - d * d, 0, 1) ** 0.7 * (0.7 + 0.6 * fbm(U * 3, V * 3, 1.0, 4, seed + 3)) + (fbm(U * 14, V * 14, 1.0, 3, seed + 6) - 0.5) * 0.12 * (d < 1)
    idx = np.arange(N * N).reshape(N, N)
    f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)[(d[:-1, :-1] < 1.05)]
    raw_mesh("net", np.stack([x + U * r, y + V * r, Z + 0.01], -1).reshape(-1, 3), f.reshape(-1, 4), Q.MAT["net"], None, True)
    rs = random.Random(seed)
    g = Geo("floats", Q.C["yellow"])
    for k in range(int(22 * r)):
        a, q = rs.uniform(0, 6.3), r * rs.uniform(0.15, 0.95)
        px, py = q * math.cos(a), q * math.sin(a)
        zz = h * max(0.0, 1 - (q / r) ** 2) ** 0.7 + 0.05
        g.use(Q.C[rs.choice(("yellow", "redp", "white"))]).ball((x + px, y + py, zz), 0.075, 10, 6, (1.3, 1, 1))
    g.flush()


def anchor_big(Q, x, y, a):
    e = empty("anchor", x, y, 0.12, rz=a, rx=-0.1)
    g = Geo("anchor_g", Q.C["rust"], bevel=0.015, parent=e)
    g.beam((-1.0, 0, 0.05), (0.75, 0, 0.1), 0.13, 0.13); g.lathe((0.9, 0, 0.1), (0, 0, 1), [(-0.03, 0.12), (0.03, 0.15), (0.03, 0.2), (-0.03, 0.2), (-0.03, 0.12)], 18, close=False)
    g.beam((0.55, -0.62, 0.12), (0.55, 0.62, 0.12), 0.08, 0.08)
    pts = [(-1.0 + 0.55 * (1 - math.cos(t)), 0.95 * math.sin(t), 0.05) for t in np.linspace(-1.35, 1.35, 13)]
    g.tube(pts, 0.085, 10)
    for s in (-1, 1):
        px, py, _ = pts[-1 if s > 0 else 0]
        g.poly([(px - 0.22, py - s * 0.05, 0.0), (px + 0.3, py + s * 0.1, 0.0), (px - 0.02, py + s * 0.24, 0.0)], (0, 0, 0.12))
    g.flush()
    for k in range(9):                   # zincir
        o = tube("link", [(x + 0.85 + k * 0.2 + 0.13 * math.cos(t), y + 0.5 + 0.08 * math.sin(k) + 0.07 * math.sin(t) * (1 if k % 2 else 0.25), 0.05 + 0.05 * math.sin(t) * (0.2 if k % 2 else 1)) for t in np.linspace(0, 6.28, 12)], 0.024, Q.C["rust"], cyclic=True)


def loft(g, L, B, sheer, keel, v0, v1, nu=48, nv=10, off=0.0):
    """Tekne kabuğu: t kıçtan başa 0..1; v omurgadan küpeşteye. İki borda birden."""
    def half(t):                         # yarım genişlik
        return B / 2 * (0.72 + 0.28 * math.sin(min(1.0, t * 2.2) * PI / 2)) * (1.0 - max(0.0, (t - 0.52) / 0.48) ** 2.3)
    for s in (-1, 1):
        def fn(u, v, s=s):
            t = u; w = v0 + (v1 - v0) * v
            rake = 0.55 * max(0.0, (t - 0.8) / 0.2) ** 2 * w
            b = half(t) * (w ** 0.42) * (0.92 + 0.08 * w)
            z = keel(t) + (sheer(t) - keel(t)) * w
            return Vector((-L / 2 + L * t + rake, s * (b + off), z))
        g.grid(fn, nu, nv)
    return half


def boat(Q, x, y, rz):
    """Karaya çekilmiş balıkçı teknesi: kızak kalasları, dökülmüş boya, kaptan köşkü, direk, sarkan lastikler."""
    C, MAT, R = Q.C, Q.MAT, Q.R
    wood = lambda nm, paint, amt: camp.mat_wood("gr_boat_" + nm, "weathered_plank_siding", 1.5, (0.6, 0.52, 0.45), dirt=0.6, paint=paint, paint_amt=amt)
    HULL, BELLY, CAB = wood("hull", (0.05, 0.16, 0.24), 0.66), wood("belly", (0.24, 0.04, 0.03), 0.62), wood("cab", (0.5, 0.48, 0.42), 0.66)
    e = empty("boat", x, y, 0.42, rz=rz, rx=-0.05)
    L, B = 7.6, 2.75
    sheer = lambda t: 1.72 + 0.95 * max(0.0, (t - 0.45) / 0.55) ** 2 + 0.18 * max(0.0, (0.3 - t) / 0.3) ** 2
    keel = lambda t: 0.0 + 0.75 * max(0.0, (t - 0.78) / 0.22) ** 1.8
    g = Geo("hull", BELLY, parent=e, sharp=60)
    loft(g, L, B, sheer, keel, 0.0, 0.52)
    g.use(HULL); half = loft(g, L, B, sheer, keel, 0.52, 1.0)
    g.use(CAB); loft(g, L, B, sheer, keel, 0.86, 0.94, nv=2, off=0.012)
    # kıç aynası
    pts = [(-L / 2, s * half(0) * (w ** 0.42) * (0.92 + 0.08 * w), sheer(0) * w) for s in (1,) for w in np.linspace(0.02, 1, 10)] + [(-L / 2, -half(0) * (w ** 0.42) * (0.92 + 0.08 * w), sheer(0) * w) for w in np.linspace(1, 0.02, 10)]
    g.use(HULL).poly(pts, (0.05, 0, 0))
    g.flush(solid=0.05)
    # güverte, küpeşte, omurga
    g = Geo("deck", C["wood"], parent=e, sharp=60)
    g.grid(lambda u, v: Vector((-L / 2 + 0.05 + (L - 0.5) * u, (v - 0.5) * 2 * half(u * 0.94) * 0.96, sheer(u * 0.94) - 0.34)), 40, 8)
    g.flush(solid=0.03)
    g = Geo("rail", C["wood_dk"], bevel=0.008, parent=e)
    for s in (-1, 1):
        ps = [Vector((-L / 2 + L * t + 0.55 * max(0.0, (t - 0.8) / 0.2) ** 2, s * (half(t) + 0.02), sheer(t) + 0.02)) for t in np.linspace(0, 0.995, 26)]
        for a, b in zip(ps[:-1], ps[1:]):
            g.beam(a, b, 0.12, 0.05); g.beam(a - Vector((0, 0, 0.36)), b - Vector((0, 0, 0.36)), 0.05, 0.07)
    g.beam((-L / 2 + 0.1, 0, -0.06), (L * 0.28, 0, -0.06), 0.14, 0.16); g.tube([(L * 0.28, 0, -0.04), (L * 0.42, 0, 0.35), (L / 2 + 0.3, 0, 1.6), (L / 2 + 0.6, 0, 2.75)], 0.07, 8)
    g.flush()
    # kaptan köşkü
    cx, zt = -1.35, 1.36
    g = Geo("cab", CAB, bevel=0.01, parent=e)
    g.box(cx, 0, zt + 0.42, 1.9, 1.5, 0.84)
    for (px, py) in ((-0.9, -0.7), (-0.9, 0.7), (0.9, -0.7), (0.9, 0.7), (0.0, 0.7), (0.0, -0.7)):
        g.box(cx + px, py, zt + 1.18, 0.09, 0.09, 0.7)
    g.box(cx, 0, zt + 1.56, 2.25, 1.85, 0.08); g.box(cx + 0.95, 0, zt + 1.2, 0.05, 0.07, 0.7)
    g.use(HULL).box(cx, 0, zt + 1.63, 2.05, 1.65, 0.05)
    g.use(C["dark"]).box(cx, 0, zt + 1.18, 1.72, 1.32, 0.66)
    g.use(C["glass"]).box(cx - 0.45, 0.7, zt + 1.18, 0.78, 0.015, 0.62)
    g.use(C["wood_dk"]).box(cx - 0.62, 0.765, zt + 0.42, 0.62, 0.03, 0.8)
    g.use(C["plank"])
    for k in range(3):
        g.box(cx + 0.46, 0.76, zt + 0.98 + k * 0.22, 1.0, 0.03, 0.15, Matrix.Rotation(R.uniform(-0.12, 0.12), 3, "Y"))
    g.flush()
    # direk, vinç, projektör, lastikler
    g = Geo("mast", C["wood_dk"], parent=e)
    g.cyl((1.0, 0, 1.3), (0.9, 0, 4.2), 0.07, 0.045, 10); g.cyl((1.0, 0, 1.9), (2.9, 0.2, 3.0), 0.045, 0.03, 8)
    g.use(C["iron"]); g.box(0.9, 0.0, 3.7, 0.05, 1.0, 0.05)
    g.cyl((1.9, -0.45, 1.75), (1.9, 0.45, 1.75), 0.16, n=16); g.cyl((1.9, -0.5, 1.75), (1.9, -0.45, 1.75), 0.26, n=18); g.cyl((1.9, 0.45, 1.75), (1.9, 0.5, 1.75), 0.26, n=18)
    g.box(1.9, 0, 1.52, 0.4, 1.1, 0.12)
    g.flush()
    for (a, b) in (((0.9, 0, 4.1), (3.7, 0, 2.6)), ((0.9, 0, 4.1), (-3.6, 0.5, 1.9)), ((0.9, 0, 4.1), (-3.6, -0.5, 1.9))):
        cable(a, b, 0.12, 0.01, C["cable"], parent=e)
    g = Geo("tyres", C["rubber"], parent=e)
    for (t, dz) in ((0.18, 0.72), (0.4, 0.68), (0.62, 0.74)):
        px = -L / 2 + L * t; py = half(t) + 0.13; pz = sheer(t) - dz
        g.lathe((px, py - 0.09, pz), (0, 1, 0), [(0, 0.17), (0.0, 0.29), (0.05, 0.32), (0.13, 0.32), (0.18, 0.29), (0.18, 0.17), (0.0, 0.17)], 24, close=False)
        g.tube([(px, py, pz + 0.3), (px, py - 0.03, sheer(t) + 0.05)], 0.014, 6)
    g.flush()
    t = stencil("YAKAMOZ", e, 1.75, 0, 0, 0.34, MAT["pw"])
    ty = 0.735
    t.location = (1.95, -(half(ty) * 0.985 + 0.05), sheer(ty) - 0.52); t.rotation_euler = (PI / 2 - 0.12, 0, 0.27)
    # kızak: takozlar, destek kalasları
    g = Geo("cradle", C["sleeper"], bevel=0.015)
    for dx in (-2.6, -0.6, 1.4):
        g.box(x + dx, y, 0.15, 0.3, 2.6, 0.3)
        for s in (-1, 1):
            g.beam((x + dx, y + s * 1.55, 0.0), (x + dx, y + s * 1.08, 1.35), 0.14, 0.14, up=(1, 0, 0))
    g.flush()


def dinghy(Q, x, y, rz):
    """Ters dönmüş sandal."""
    C = Q.C
    H = camp.mat_wood("gr_dinghy", "weathered_plank_siding", 1.2, (0.6, 0.52, 0.45), dirt=0.6, paint=(0.42, 0.4, 0.34), paint_amt=0.6)
    e = empty("dinghy", x, y, 0.72, rz=rz, rx=PI - 0.18)
    g = Geo("dinghy_h", H, parent=e, sharp=60)
    loft(g, 3.4, 1.35, lambda t: 0.62 + 0.16 * max(0.0, (t - 0.5) / 0.5) ** 2, lambda t: 0.0 + 0.3 * max(0.0, (t - 0.8) / 0.2) ** 2, 0.0, 1.0, 34, 9)
    g.flush(solid=0.03)
    g = Geo("dinghy_k", C["wood_dk"], bevel=0.006, parent=e); g.beam((-1.68, 0, -0.03), (1.1, 0, -0.03), 0.06, 0.08); g.flush()


def forklift(Q, x, y, rz, paint):
    """Terk edilmiş forklift: karşı ağırlık, koruma kafesi, asansör, çatallar."""
    C = Q.C
    e = empty("forklift", x, y, 0.0, rz=rz)
    g = Geo("fl", paint, bevel=0.03, seg=2, parent=e)
    g.box(-0.62, 0, 0.62, 0.75, 1.05, 0.72, taper=0.94); g.box(0.12, 0, 0.42, 0.9, 1.0, 0.34); g.box(-0.35, 0, 0.94, 0.5, 0.7, 0.16)
    g.use(C["iron"])
    for (a, b) in (((-0.72, 0.46, 0.95), (-0.42, 0.44, 2.02)), ((0.5, 0.46, 0.6), (0.3, 0.44, 2.02))):
        for s in (-1, 1):
            g.beam((a[0], s * a[1], a[2]), (b[0], s * b[1], b[2]), 0.06, 0.06)
    for k in range(6):
        g.box(-0.42 + k * 0.144, 0, 2.05, 0.04, 0.94, 0.04)
    for s in (-1, 1):
        g.box(-0.06, s * 0.44, 2.05, 0.8, 0.05, 0.06)
        g.box(0.72, s * 0.34, 1.05, 0.12, 0.1, 2.1); g.box(0.86, s * 0.26, 0.09, 0.06, 0.12, 0.5)
        g.box(1.36, s * 0.26, 0.07, 1.05, 0.12, 0.045, taper=0.96)
    g.box(0.72, 0, 2.06, 0.12, 0.78, 0.08); g.box(0.74, 0, 1.0, 0.08, 0.6, 0.07); g.box(0.84, 0, 0.42, 0.05, 0.86, 0.09); g.cyl((0.68, 0, 0.3), (0.68, 0, 1.7), 0.05, n=12)
    g.use(C["rubber"])
    g.box(-0.36, 0, 1.07, 0.46, 0.5, 0.12); g.box(-0.58, 0, 1.32, 0.1, 0.48, 0.46)
    for (px, r) in ((-0.62, 0.24), (0.42, 0.31)):
        for s in (-1, 1):
            g.lathe((px, s * 0.52 - 0.1, r), (0, 1, 0), [(0, r * 0.55), (0.0, r * 0.94), (0.03, r), (0.17, r), (0.2, r * 0.94), (0.2, r * 0.55)], 26)
    g.use(C["rust_dk"])
    for (px, r) in ((-0.62, 0.24), (0.42, 0.31)):
        for s in (-1, 1):
            g.cyl((px, s * 0.52 - 0.07, r), (px, s * 0.52 + 0.07, r), r * 0.56, n=18)
    g.tube([(0.24, 0.1, 0.62), (0.12, 0.1, 1.2)], 0.022, 8); g.lathe((0.1, 0.1, 1.24), (-0.4, 0, 1), [(0, 0.17), (0.02, 0.185), (0.04, 0.17), (0.02, 0.155), (0, 0.17)], 20, close=False)
    g.flush()
