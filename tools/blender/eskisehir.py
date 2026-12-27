"""Eskişehir — lokomotif şehri: fabrikanın manevra avlusu (gece savunmasının ikinci haritası, sıfırdan).

Solda yükleme rampası (savunanların yeri), üstünde vagon kasasından barınak ve kömür kulesi (nişancı); kuzey hatta "Son
Tren"in zırhlı savaş vagonu; ortada durmuş döner köprü ve raylar; arkada ölü lokomotifler, önde teker takımları, kazan
gövdesi, kömür. Kuru bozkır otu, kurum, yağ. build_front.py --city eskisehir çağırır: layout(G) yerleşimi, build(G) sahneyi kurar.
Birim metre; x düşmana doğru (ekranda sağa), y kameraya, z yukarı."""
import bpy, math, random, os
import numpy as np
from mathutils import Vector, Matrix
from common import *
import common
from geo import *
import geo, stock, camp, train, ruins, street
import campkit as CK
import stonekit as SK
import rubblekit as RB
import ride_train
from camp import model, anchor, corr_sheet
from ruinkit import fbm, craters, raw_box, raw_mesh, text, wall_x, plates, cyl_obj, field
from siperkit import sandbag_wall, sandbag_ring
from ride_ground import Land

PXM = PX
ZT = 1.30                       # rampa üstü
XT, XS, STAIR_Y = -5.0, -3.0, (1.75, 3.05)
XW = -13.6                      # rampanın kadraj dışındaki batı ucu
YS, YN = 8.6, -4.35             # rampanın güney ve kuzey kenarı
TA, TB, TC = -6.35, 0.6, 7.15   # savaş vagonunun hattı, döner köprünün hattı, güney hattı
TW, TF = -9.95, 10.75           # arkadaki lokomotif mezarlığı, öndeki kör hat
TT = (10.2, 0.6, 5.0)           # döner köprü: ortası, yarıçapı
TT_ANG = math.radians(13)       # köprü yarı yolda kalmış
WDX = -0.95                     # savaş vagonunun kayması (ride_train eksenine göre)
COAL = (-13.2, -7.75, 4.95, YS, 3.05)      # kömür kulesi: x0, x1, y0, y1, üstü
HUT = (-10.55, -2.75, 4.6)       # barınak: ortası, boyu
HALL_Y = -9.15                  # fabrika salonunun güney yüzü (savaş vagonunun arkası)
DECK = ride_train.DECK
SPOTS = []
NIGHT = {"moon": 2.7, "sky": 0.062}


def layout(G):
    """Oyunun yerleşimi: aynı biçim, bambaşka mevziler."""
    m = G["m"]; P = lambda x, y, z=0.0: [m(x), m(y), m(z)]
    G.update({
        "XF": m(-13.0), "XT": m(XT), "ZT": m(ZT), "XS": m(XS), "STAIR": (m(STAIR_Y[0]), m(STAIR_Y[1])),
        "HERO": (m(-5.85), m(-0.75), m(ZT)), "TURRET": None,
        "POSTS": [
            {"p": P(-5.85, -3.05, ZT), "kind": "terrace"}, {"p": P(-5.85, 4.5, ZT), "kind": "terrace"},
            {"p": P(-1.8, -4.0), "kind": "line"}, {"p": P(-1.8, 4.6), "kind": "line"},
            {"p": P(-4.35, TA + 0.72, DECK), "kind": "deck", "cover": "high", "via": [P(-6.9, -3.9)[:2], P(-6.9, TA + 0.6)[:2]]},
            {"p": P(-1.8, 1.9), "kind": "line"}, {"p": P(-1.8, -1.9), "kind": "line"}, {"p": P(-1.8, 7.2), "kind": "line"},
        ],
        "NESTS": [
            {"kind": "mg", "p": P(-2.75, TA, DECK + 0.02), "deck": True}, {"kind": "mg", "p": P(-6.25, 6.85, ZT)},
            {"kind": "mortar", "p": P(-3.55, -2.75)}, {"kind": "agl", "p": P(-3.45, 5.55)},
        ],
        "PERCH": {"p": P(-8.45, 6.75, COAL[4]), "sill": m(COAL[4] + 1.0), "ang": 0.0, "half": 60.0},
        "DOOR": [m(-10.3), m(-1.2)],
        "SPAWNS": [
            {"name": "Fabrika kapısı", "a": [m(25.2), m(-5.6)], "b": [m(25.2), m(6.4)], "enter": "walk"},
            {"name": "Kuzey hattı", "a": [m(25.0), m(-7.4)], "b": [m(25.8), m(-3.0)], "enter": "walk"},
            {"name": "Güney hattı", "a": [m(25.0), m(2.5)], "b": [m(25.8), m(7.6)], "enter": "walk"},
        ],
    })
    d0, d1 = ride_train.X0 + WDX, ride_train.X1 + WDX
    G["EXTRA"] = {"city": "eskisehir", "road_dz": 0.0,
                  # yüksek döşemeler: savaş vagonu, kömür kulesi
                  "decks": [[m(d0), m(d1), m(TA - 1.3), m(TA + 1.3), m(DECK)], [m(-7.5), m(-6.3), m(TA + 1.2), m(YN + 0.1), m(DECK)], [m(COAL[0]), m(COAL[1]), m(COAL[2]), m(COAL[3]), m(COAL[4])]]}


# ------------------------------------------------------------------ zemin
class Yard(Land):
    """Aynı katmanlı zemin malzemesi, tekrarsız gürültüyle."""
    def noise(self, scale, detail=5.0, rough=0.6, w=0.0):
        b = self.b; nd = b.node("ShaderNodeTexNoise", noise_dimensions="4D", i_Scale=scale, i_Detail=detail, i_Roughness=rough)
        b.link(self.vec, nd.inputs["Vector"]); nd.inputs["W"].default_value = w; return nd.outputs["Fac"]


def S_(d, a, b):
    t = np.clip((d - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def seg_dist(X, Y, p, q):
    (ax, ay), (bx, by) = p, q; L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L
    s = np.clip((X - ax) * ux + (Y - ay) * uy, 0, L); return np.hypot(X - ax - ux * s, Y - ay - uy * s)


def polar(r, a):
    return TT[0] + r * math.cos(a), TT[1] + r * math.sin(a)


XR = 31.0
A1, A2_ = math.radians(-23.5), math.radians(21.5)      # köprüden doğuya açılan iki kısa hat
LINES = [   # (başı, sonu, canlı mı, tohum)
    ((-18.0, TA), (XR, TA), True, 1), ((XT + 0.15, TB), (TT[0] - TT[2] - 0.55, TB), False, 2), ((TT[0] + TT[2] + 0.55, TB), (XR, TB), False, 3),
    ((-4.6, TC), (XR, TC), False, 4), (polar(TT[2] + 0.55, A1), polar(17.0, A1), False, 5), (polar(TT[2] + 0.55, A2_), polar(16.6, A2_), False, 6),
    ((-3.0, TW), (XR, TW), False, 7), ((-9.0, TF), (XR, TF), False, 8)]
CR = [(4.0, -3.0, 0.95, 0.15), (17.6, -2.6, 1.35, 0.19), (20.6, 4.2, 1.5, 0.2), (3.7, 4.2, 0.75, 0.10), (15.6, 6.0, 0.8, 0.10), (23.6, -4.6, 1.1, 0.15), (7.2, -5.0, 0.6, 0.07)]
PUD = [(2.1, -1.7, 1.0, 0.55), (16.9, 3.0, 1.35, 0.6), (5.6, 5.7, 1.1, 0.45), (21.6, -1.0, 1.5, 0.6), (13.6, -4.75, 1.3, 0.42), (-3.4, -4.9, 0.7, 0.4), (24.5, 6.0, 1.2, 0.5), (-1.6, 9.6, 1.2, 0.5), (11.6, 7.9, 1.2, 0.35), (8.0, 9.2, 0.9, 0.4)]
SLABS = [(1.0, 4.9, -4.9, -0.7), (15.9, 25.5, -4.6, -1.0), (0.9, 5.2, 2.2, 5.6), (16.3, 22.6, 2.3, 5.4), (-4.9, 0.6, -5.0, 8.4)]


def ground():
    """Tek yükseklik ağı: kurumlu toprak, balast, kırık beton döşemeler, çukur, su birikintisi."""
    res = 0.05; xs = np.arange(-18.0, XR, res); ys = np.arange(-17.0, 17.5, res); X, Y = np.meshgrid(xs, ys, indexing="ij")
    w = (fbm(X, Y, 0.9, 4, 21) - 0.5); w2 = (fbm(X, Y, 3.2, 3, 22) - 0.5)
    Z = (fbm(X, Y, 0.28, 4, 3) - 0.5) * 0.15 + (fbm(X, Y, 1.7, 4, 9) - 0.5) * 0.055
    M = {k: np.zeros_like(X) for k in ("bal", "conc", "grass", "burn", "gravel", "wet", "oil", "rust")}
    # beton döşemeler: kenarı kırık, plaka plaka oturmuş
    pl = plates(X, Y, 420, 35, 0.030, -5.2, 26.0, -5.3, 8.8); c = np.zeros_like(X)
    for (x0, x1, y0, y1) in SLABS:
        d = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y)) + w * 1.5 + w2 * 0.5
        c = np.maximum(c, S_(d, 0.0, 0.06))
    c *= S_(fbm(X, Y, 0.42, 4, 71) + 0.10 * (X < 1.0), 0.40, 0.42)              # yer yer sökülmüş
    joint = np.minimum(np.abs((X + 0.03 * np.sin(Y * 2)) % 2.4 - 1.2), np.abs((Y + 0.9) % 2.2 - 1.1))
    Z = Z * (1 - c) + c * (0.035 + pl * 0.55 + (fbm(X, Y, 0.5, 3, 5) - 0.5) * 0.05 - 0.05 * (1 - S_(joint, 0.0, 0.035)))
    M["conc"] = c
    # raylar: balast yatağı
    bal = np.zeros_like(X); mid = np.zeros_like(X)
    for (p, q, live, sd) in LINES:
        d = seg_dist(X, Y, p, q) + w * 0.55; bal = np.maximum(bal, 1 - S_(d, 1.35, 2.05)); mid = np.maximum(mid, 1 - S_(d, 0.25, 0.75))
    bal *= 1 - 0.35 * S_(fbm(X, Y, 0.35, 4, 77), 0.50, 0.62)
    kb = bal * (1 - c * 0.55); Z = Z * (1 - kb) + kb * (0.012 + w2 * 0.05); M["bal"] = kb; M["oil"] = np.maximum(M["oil"], mid * S_(fbm(X, Y, 0.6, 4, 12), 0.36, 0.60) * 0.9)
    # döner köprünün çukuru ve taş çemberi çevresi
    r = np.hypot(X - TT[0], Y - TT[1]); Z = np.where(r < TT[2] + 0.42, -0.62, Z)
    # çukurlar ve yanık
    for k, (cx, cy, rr, dp) in enumerate(CR):
        t = np.hypot(X - cx, Y - cy) / rr + w * 0.5
        M["conc"] *= 1 - 0.96 * (1 - S_(t, 0.75, 1.1)); M["bal"] *= 1 - 0.7 * (1 - S_(t, 0.7, 1.1)); M["burn"] = np.maximum(M["burn"], (1 - S_(t, 0.6, 1.9)) * 0.95); M["gravel"] = np.maximum(M["gravel"], (1 - S_(t, 0.9, 1.5)) * 0.8)
    keep = r > TT[2] + 0.5
    Z += craters(X, Y, CR) * keep
    for (bx, by, br) in ((7.0, -8.0, 2.6), (13.0, -8.2, 2.4), (20.0, -8.3, 2.2), (17.5, 9.4, 2.4), (-2.8, -0.75, 0.75), (1.5, 9.8, 1.6)):
        M["burn"] = np.maximum(M["burn"], (1 - S_(np.hypot(X - bx, Y - by) / br + w * 0.9, 0.35, 1.05)) * 0.85)
    # su birikintileri: düz ve parlak
    for (cx, cy, rr, sq) in PUD:
        t = np.hypot((X - cx), (Y - cy) / sq) / rr + w * 1.3 + w2 * 0.25; q = 1 - S_(t, 0.62, 0.80); Z = np.where(keep, Z * (1 - q) + q * (-0.045), Z)
        M["wet"] = np.maximum(M["wet"], np.maximum(q, 0.5 * (1 - S_(t, 0.8, 1.15))))
    for (ox, oy, rr) in ((3.4, TB, 1.6), (17.5, TB, 1.8), (6.0, -8.2, 2.2), (9.5, -8.1, 2.4), (13.0, -8.4, 1.8), (-3.4, TA + 2.2, 1.0), (20.0, TC, 1.5), (5.0, TC, 1.4), (12.5, 9.7, 1.6)):
        M["oil"] = np.maximum(M["oil"], (1 - S_(np.hypot(X - ox, (Y - oy) * 1.3) / rr + w * 1.2 + w2 * 0.4, 0.45, 0.95)) * 0.9)
    M["rust"] = S_(fbm(X, Y, 0.55, 4, 61), 0.52, 0.66) * (0.35 + 0.65 * M["bal"])
    g = S_(fbm(X, Y, 0.33, 5, 81), 0.46, 0.60) * (1 - M["conc"] * 0.96) * (1 - M["burn"]) * (1 - np.clip(M["wet"] * 1.6, 0, 1)) * (1 - 0.6 * M["oil"])
    M["grass"] = np.clip(g * (0.42 + 0.58 * S_(np.abs(Y - 1.0), 5.0, 9.0)) * (1 - 0.45 * M["bal"]), 0, 1)
    # rampanın altı görünmez: ağ orada düz
    mt = mat_ground(); nx, ny = X.shape
    me = bpy.data.meshes.new("land"); me.vertices.add(nx * ny); me.vertices.foreach_set("co", np.stack([X, -Y, Z], -1).astype(np.float32).ravel())
    idx = np.arange(nx * ny).reshape(nx, ny); fa = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    me.loops.add(len(fa) * 4); me.loops.foreach_set("vertex_index", fa.astype(np.int32).ravel())
    me.polygons.add(len(fa)); me.polygons.foreach_set("loop_start", np.arange(0, len(fa) * 4, 4, dtype=np.int32)); me.update(calc_edges=True)
    for nm, ks in (("mA", ("bal", "conc", "grass", "burn")), ("mB", ("gravel", "wet", "oil", "rust"))):
        at = me.color_attributes.new(nm, "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.stack([M[k] for k in ks], -1).astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(fa), bool)); me.materials.append(mt); new_obj("land", me, ground_coll)

    def H(x, y):
        return float(Z[min(max(int((x + 18.0) / res), 0), nx - 1), min(max(int((y + 17.0) / res), 0), ny - 1)])
    H.m = lambda k, x, y: float(M[k][min(max(int((x + 18.0) / res), 0), nx - 1), min(max(int((y + 17.0) / res), 0), ny - 1)])
    return H


def mat_ground():
    L = Yard("es_ground"); b = L.b
    bal, conc, grass, burn = L.attr("mA"); gravel, wet, oil, rust = L.attr("mB")
    n1 = L.noise(0.42, 6.0); n2 = L.noise(2.4, 6.0, 0.65, 4.0); n3 = L.noise(0.9, 6.0, 0.6, 7.0)
    L.lay(L.tex("dirt", 25, (1.75, 1.66, 1.52), sat=0.55, val=1.2))                                          # açık boz bozkır toprağı
    L.lay(L.tex("withered_grass", 33, (0.50, 0.455, 0.385), sat=0.75), L.rng(n1, 0.44, 0.60), 0.55, 1.0)
    L.lay(L.tex("brown_mud_rocks_01", 30, (1.15, 1.10, 1.05), sat=0.42), L.rng(n3, 0.50, 0.60), 0.45, 1.6)     # çakıllı yerler
    L.lay(L.tex("tarred_gravel", 40, (1.10, 1.06, 1.02), val=1.45), L.mul(L.rng(n2, 0.50, 0.66), 0.55), 0.5, 1.2)     # kömür cürufu
    L.lay(L.tex("bicolour_gravel", 40, (0.62, 0.59, 0.55)), gravel, 0.6, 1.4)
    L.lay(L.tex("withered_grass", 36, (0.50, 0.43, 0.31), sat=0.95), L.mul(grass, 0.85), 0.6, 1.4)
    L.lay(L.tex("burned_ground_01", 34, (1.25, 1.12, 0.86), sat=0.8), L.mul(grass, L.rng(n2, 0.44, 0.60)), 0.6, 1.4)
    # beton: iki ayrı yaşta plaka, demir pası, çatlak
    C = L.tex("cracked_concrete_02", 25, (1.10, 1.07, 1.01), sat=0.45); mc = L.lay(C, conc, 0.18, 1.2)
    D = L.tex("concrete_floor_damaged_01", 27, (2.9, 2.86, 2.76), sat=0.35); q = L.mul(mc, L.rng(n1, 0.47, 0.56)); L.c = b.mix(q, L.c, D["col"]); L.h = L.fmix(q, L.h, D["h"])
    L.tone(L.mul(mc, L.rng(n3, 0.54, 0.72), 0.45), (0.060, 0.048, 0.038))
    vo = b.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=0.9); wv = b.node("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
    nz = b.node("ShaderNodeTexNoise", i_Scale=2.2, i_Detail=5.0, i_Roughness=0.65); b.link(L.vec, nz.inputs["Vector"])
    b.link(nz.outputs["Color"], wv.inputs[0]); wv.inputs[1].default_value = (0.45, 0.45, 0.0); b.link(L.vec, wv.inputs[2]); b.link(wv.outputs[0], vo.inputs["Vector"])
    ck = L.mul(L.rng(vo.outputs[0], 0.016, 0.004), mc, L.rng(n2, 0.40, 0.52)); L.tone(L.mul(ck, 0.85), (0.010, 0.009, 0.008)); L.h = b.math("SUBTRACT", L.h, L.mul(ck, 0.8))
    # balast
    mb = L.lay(L.tex("leaf_scattered_gravel", 66, (1.9, 1.84, 1.74), sat=0.25), bal, 0.6, 2.0)
    L.tone(L.mul(rust, 0.42), (0.085, 0.040, 0.022))
    mk = L.lay(L.tex("burned_ground_01", 40, (0.30, 0.29, 0.29), sat=0.4), burn, 0.5, 1.3)
    # yağ: emmiş, parlak
    n4 = L.rng(n2, 0.34, 0.60); mo = L.mul(oil, n4); L.tone(L.mul(mo, 0.86), (0.010, 0.0085, 0.0075)); L.r = L.fmix(L.mul(mo, 0.8), L.r, 0.30)
    # su: bulanık, düz
    ww = L.rng(wet, 0.35, 0.75); L.tone(L.mul(L.rng(wet, 0.05, 0.5), 0.45), (0.012, 0.010, 0.008)); L.tone(ww, (0.022, 0.019, 0.015)); L.r = L.fmix(ww, L.mul(L.r, b.math("SUBTRACT", 1.0, L.mul(wet, 0.4))), 0.06); L.h = L.mul(L.h, b.math("SUBTRACT", 1.0, ww))
    return L.done(0.9, 0.022, 0.05)


def stones_at(x, y, H, size, mat, seed):
    """Tek tek taşlar: tek ağda, her biri ayrı boyda ve dönüşte."""
    n = len(x); rs = np.random.RandomState(seed); base, faces = camp._rock(random.Random(4)); base = np.array(base)
    sz = size[0] + (size[1] - size[0]) * rs.uniform(0, 1, n) ** 2.0; a = rs.uniform(0, 6.28, n); b_ = rs.uniform(-0.9, 0.9, n)
    v = np.repeat(base[None], n, 0) * rs.uniform(0.7, 1.3, (n, 1, 3)) * sz[:, None, None]
    ca, sa, cb, sb = np.cos(a)[:, None], np.sin(a)[:, None], np.cos(b_)[:, None], np.sin(b_)[:, None]
    X, Y, Z = v[..., 0], v[..., 1], v[..., 2]; X, Z = X * cb - Z * sb, X * sb + Z * cb; X, Y = X * ca - Y * sa, X * sa + Y * ca
    zz = np.array([H(p, q) for p, q in zip(x, y)])
    vs = np.stack([X + x[:, None], -(Y + y[:, None]), Z + (zz + sz * 0.2)[:, None]], -1).reshape(-1, 3).astype(np.float32)
    lv, ls, c = [], [], 0
    for f in faces:
        ls.append(c); lv += list(reversed(f)); c += len(f)
    nl, nb = len(lv), len(base); me = bpy.data.meshes.new("stones"); me.vertices.add(len(vs)); me.vertices.foreach_set("co", vs.ravel())
    L = (np.array(lv)[None] + np.arange(n)[:, None] * nb).ravel().astype(np.int32); me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L)
    Q = (np.array(ls)[None] + np.arange(n)[:, None] * nl).ravel().astype(np.int32); me.polygons.add(len(Q)); me.polygons.foreach_set("loop_start", Q); me.update(calc_edges=True)
    me.materials.append(mat); new_obj("stones", me, ground_coll)


def gravel(H, n, seed, dens, size, mat, box=(-6.0, 27.0, -13.5, 14.0)):
    rs = np.random.RandomState(seed); x, y = rs.uniform(box[0], box[1], n), rs.uniform(box[2], box[3], n); k = rs.uniform(0, 1, n) < np.array([dens(p, q) for p, q in zip(x, y)])
    stones_at(x[k], y[k], H, size, mat, seed + 1); print("TAS", int(k.sum()), flush=True)


def mat_ballast():
    """Kırık taş balast: gri kireçtaşı, tek tük pas sıçramış; taş başına ton."""
    b = MB("es_ballast"); vec = b.node("ShaderNodeTexCoord").outputs["Object"]; r = b.node("ShaderNodeNewGeometry").outputs["Random Per Island"]
    c = b.ramp(r, [(0.0, (0.082, 0.074, 0.066)), (0.35, (0.140, 0.127, 0.112)), (0.62, (0.190, 0.174, 0.154)), (0.80, (0.140, 0.098, 0.072)), (0.95, (0.235, 0.217, 0.193)), (1.0, (0.29, 0.27, 0.245))])
    b.set("Base Color", b.mix(b.math("MULTIPLY", geo._rng(b, b.noise(vec, 0.8, 5, 0.65), 0.46, 0.70), 0.55), c, (0.095, 0.054, 0.035))); b.set("Roughness", 0.9)
    b.bump(b.noise(vec, 46, 4), 0.35, 0.004); return b.mat


def mat_straw():
    """Kurumuş bozkır otu: sap sap saman, kimi grileşmiş, dibi koyu."""
    b = MB("es_straw"); r = b.node("ShaderNodeNewGeometry").outputs["Random Per Island"]
    c = b.ramp(r, [(0.0, (0.115, 0.088, 0.048)), (0.35, (0.235, 0.178, 0.092)), (0.62, (0.330, 0.258, 0.140)), (0.82, (0.200, 0.172, 0.118)), (1.0, (0.135, 0.128, 0.062))])
    b.set("Base Color", b.mix(b.math("MULTIPLY", geo.ao_mask(b, 0.10), 0.75), c, (0.030, 0.023, 0.014))); b.set("Roughness", 0.8); return b.mat


def steppe(H, n, dens, h_rng, seed, pts=None):
    """Kuru ot tutamları: her sap ayrı, uca doğru incelir ve rüzgârla aynı yana yatar. Tek ağ."""
    rs = np.random.RandomState(seed)
    if pts is None:
        x, y = rs.uniform(-6.0, 27.0, n), rs.uniform(-12.6, 13.6, n); k = rs.uniform(0, 1, n) < np.array([dens(p, q) for p, q in zip(x, y)]); x, y = x[k], y[k]
    else:
        x, y = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    nt = len(x)
    if not nt:
        return
    th = h_rng[0] + (h_rng[1] - h_rng[0]) * rs.uniform(0, 1, nt) ** 1.7; nb = (9 + 46 * rs.uniform(0.2, 1, nt) * (th / h_rng[1])).astype(int)
    T = np.repeat(np.arange(nt), nb); N = len(T); a = rs.uniform(0, 6.283, N); rad = np.sqrt(rs.uniform(0, 1, N)) * 0.055 * (0.5 + th[T] / h_rng[1])
    h = th[T] * rs.uniform(0.45, 1.0, N); lean = rs.uniform(0.12, 0.85, N) * h; la = a + rs.normal(0, 0.7, N)
    bx, by = x[T] + rad * np.cos(a), y[T] + rad * np.sin(a); z0 = np.array([H(p, q) for p, q in zip(x, y)])[T] - 0.012
    dx, dy = np.cos(la) * lean + 0.22 * h, np.sin(la) * lean * 0.9 + 0.05 * h; w = 0.0042 + 0.0035 * rs.uniform(0, 1, N); px, py = -np.sin(la), np.cos(la)
    V = []
    for (t, ww) in ((0.0, 1.0), (0.45, 0.85), (0.8, 0.5)):
        cx, cy, cz = bx + dx * t ** 1.8, by + dy * t ** 1.8, z0 + h * (t - 0.18 * t ** 3)
        V += [np.stack([cx - px * w * ww, -(cy - py * w * ww), cz], -1), np.stack([cx + px * w * ww, -(cy + py * w * ww), cz], -1)]
    V.append(np.stack([bx + dx, -(by + dy), z0 + h * 0.82], -1)); V = np.stack(V, 1)
    f4 = np.array([[0, 1, 3, 2], [2, 3, 5, 4]]); f3 = np.array([[4, 5, 6]]); o = np.arange(N)[:, None, None] * 7
    L = np.concatenate([(f4[None] + o).reshape(N, 8), (f3[None] + o).reshape(N, 3)], 1).ravel().astype(np.int32); ls = (np.array([0, 4, 8])[None] + np.arange(N)[:, None] * 11).ravel().astype(np.int32)
    me = bpy.data.meshes.new("steppe"); me.vertices.add(N * 7); me.vertices.foreach_set("co", V.reshape(-1, 3).astype(np.float32).ravel()); me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L)
    me.polygons.add(len(ls)); me.polygons.foreach_set("loop_start", ls); me.update(calc_edges=True); me.materials.append(bpy.data.materials.get("es_straw") or mat_straw()); new_obj("steppe", me, ground_coll); print("OT", nt, N, flush=True)


_PART = {}


def model_parts(name):
    import re
    if name not in _PART:
        _PART[name] = ["^" + re.escape(o.name) + "$" for o in common._import_model(name) if o.type == "MESH"]
    return _PART[name]


def scatter(H, name, n, dens, sc_rng, seed, tilt=0.12, sink=0.0, split=False, box=(-5.0, 27.0, -12.6, 13.6)):
    rs = random.Random(seed); c = 0; ps = model_parts(name) if split else [None]
    for i in range(n):
        x, y = rs.uniform(box[0], box[1]), rs.uniform(box[2], box[3])
        if rs.random() > dens(x, y):
            continue
        model(name, x, y, H(x, y), rs.uniform(0, 6.28), rs.uniform(*sc_rng), (rs.gauss(0, tilt), rs.gauss(0, tilt)), rs.choice(ps), sink, ground=True); c += 1
    print("SERP", name, c, flush=True)


# ------------------------------------------------------------------ hatlar
def track(M, p, q, live, seed, z0=0.045):
    """Ahşap traversli hat, herhangi bir doğrultuda. live: hâlâ kullanılan (parlak) ray."""
    L = math.hypot(q[0] - p[0], q[1] - p[1]); a = math.atan2(q[1] - p[1], q[0] - p[0]); rs = random.Random(seed)
    e = anchor("trk", p[0], p[1], 0.0, a); g = Geo("sleepers", M["sleeper"], bevel=0.018, seg=1, coll=ground_coll, parent=e)
    x = 0.25
    while x < L:
        if live or rs.random() > 0.08:
            dz, r = rs.gauss(0, 0.007 if live else 0.012), rs.gauss(0, 0.012 if live else 0.045); dy = rs.gauss(0, 0.03)
            g.use(M["sleeper"]).box(x, dy, z0 - 0.045 + dz, 0.24, 2.45 + rs.uniform(-0.12, 0.12), 0.13, r)
            for s in (-0.75, 0.75):
                g.use(M["rust_dk"]).box(x, s, z0 + 0.028 + dz, 0.16, 0.27, 0.016)
                for u in (-0.11, 0.11):
                    g.cyl((x + 0.03, s + u, z0 + 0.03), (x + 0.03, s + u, z0 + 0.07), 0.016, n=6)
        x += 0.64 + (0 if live else rs.gauss(0, 0.03))
    g.flush()
    g = Geo("rails", M["rail"] if live else M["rust"], coll=ground_coll, parent=e); ph = rs.uniform(0, 6)
    for s in (-0.75, 0.75):
        camp.rail(g, 0.0, L, s, z0 + 0.03, None if live else (lambda x, s=s: (0.035 * math.sin(x * 0.7 + ph + s), 0)))
        x = rs.uniform(1, 7)
        while x < L:
            for o in (-1, 1):
                g.use(M["rust_dk"]).box(x, s + o * 0.028, z0 + 0.10, 0.56, 0.018, 0.075)
                for u in (-0.2, -0.08, 0.08, 0.2):
                    g.cyl((x + u, s + o * 0.03, z0 + 0.10), (x + u, s + o * 0.06, z0 + 0.10), 0.014, n=6)
            x += 8.0
        g.use(M["rail"] if live else M["rust"])
    g.flush()


def turntable(M):
    """Üstü kalas kaplı döner köprü: taş çember, çelik kirişler, dişli kol; yarı yolda durmuş, yer yer çökmüş."""
    cx, cy, R = TT; rs = random.Random(12)
    # taş/beton çember
    n = 44; g = Geo("ring", M["ringstone"], bevel=0.02, seg=1, coll=ground_coll)
    for i in range(n):
        a0, a1 = 2 * PI * i / n, 2 * PI * (i + 1) / n - 0.006; dz = rs.gauss(0, 0.012)
        r0, r1 = R + 0.02, R + 0.52 + rs.uniform(-0.02, 0.02); zt = 0.055 + dz
        pts = [(cx + r * math.cos(a), cy + r * math.sin(a)) for (r, a) in ((r0, a0), (r1, a0), (r1, (a0 + a1) / 2), (r1, a1), (r0, a1), (r0, (a0 + a1) / 2))]
        k = len(pts); v = [(x, y, -0.65) for x, y in pts] + [(x, y, zt) for x, y in pts]
        g.add(v, [tuple(range(k, 2 * k)), tuple(reversed(range(k)))] + [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)])
    g.flush()
    e = anchor("turn", cx, cy, 0.0, TT_ANG)
    # taşıyıcı: iki ana kiriş, enine kuşaklar, çember rayı
    g = Geo("girder", M["rust_dk"], bevel=0.006, seg=1, parent=e, coll=ground_coll)
    for s in (-1, 1):
        g.box(0, s * 0.8, -0.24, 2 * R - 0.2, 0.05, 0.38); g.box(0, s * 0.8, -0.05, 2 * R - 0.2, 0.22, 0.03); g.box(0, s * 0.8, -0.42, 2 * R - 0.2, 0.22, 0.03)
        for r_ in (2.2, 3.4):
            h = math.sqrt(max(0.0, R * R - r_ * r_)); g.box(0, s * r_, -0.12, 2 * h - 0.2, 0.06, 0.16)
    for i in range(-4, 5):
        h = math.sqrt(R * R - (i * 1.1) ** 2) - 0.15; g.box(i * 1.1, 0, -0.16, 0.07, 2 * h, 0.14)
    g.use(M["rust"]).tube([((R - 0.35) * math.cos(t * 2 * PI / 90), (R - 0.35) * math.sin(t * 2 * PI / 90), -0.50) for t in range(91)], 0.035, 6)
    g.flush()
    # kalaslar: köprüye dik; iki sıra, uçları çembere göre kesik; kimi yok, kimi yenilenmiş, kimi sac
    missing = {(-13, 1), (-12, 1), (6, -1), (15, 1), (16, -1), (-17, -1)}; steel = {(-6, 1), (-5, 1), (9, -1), (10, -1)}
    g = Geo("deck", M["deckw"], bevel=0.010, seg=1, parent=e, coll=ground_coll); w = 0.262; i = -19
    while i * w < R:
        x = i * w + w / 2
        if abs(x) < R - 0.06:
            h = math.sqrt((R - 0.05) ** 2 - x * x)
            for s in (-1, 1):
                if (i, s) in missing or h < 0.95:
                    continue
                a, b_ = 0.93, h - rs.uniform(0.0, 0.05); dz = rs.gauss(0, 0.007); rot = Matrix.Rotation(rs.gauss(0, 0.004), 3, "Z") @ Matrix.Rotation(rs.gauss(0, 0.004), 3, "X")
                if (i, s) in steel:
                    continue
                cut = rs.random()
                mt = M["deckw"] if rs.random() < 0.72 else (M["deckw2"] if rs.random() < 0.7 else M["plank"])
                if cut < 0.25 and b_ - a > 1.6:            # ortadan eklenmiş ya da kırık
                    c = a + (b_ - a) * rs.uniform(0.35, 0.65); g.use(mt).box(x, s * (a + c) / 2, 0.0 + dz, w - 0.016, c - a - 0.015, 0.07, rot)
                    g.use(M["deckw2"]).box(x + rs.uniform(-0.01, 0.01), s * (c + b_) / 2, rs.gauss(0, 0.012), w - 0.02, b_ - c - 0.01, 0.07, rot)
                else:
                    g.use(mt).box(x, s * (a + b_) / 2, 0.0 + dz, w - 0.016, b_ - a, 0.07, rot)
                for yy in (0.80 + 0.2, 2.2, 3.4):
                    if yy < b_ - 0.1:
                        for u in (-0.06, 0.06):
                            g.use(M["rust_dk"]).cyl((x + u, s * yy, 0.03 + dz), (x + u, s * yy, 0.042 + dz), 0.012, n=6)
            if abs(x) < R - 0.25:       # rayların arası
                g.use(M["deckw"] if rs.random() < 0.8 else M["deckw2"]).box(x, rs.gauss(0, 0.01), rs.gauss(0, 0.005), w - 0.016, 1.34 if h > 0.9 else 2 * h, 0.07)
        i += 1
    for (x, y, sx, sy) in ((-5.5 * w + w / 2, 2.55, 2 * w + 0.1, 3.1), (10 * w, -2.3, 2 * w + 0.12, 2.7)):         # yamalı baklavalı sac
        g.use(M["plate_tr"]).box(x, y, 0.045, sx, sy, 0.012, rs.gauss(0, 0.02))
    g.flush()
    # köprünün kendi rayları
    g = Geo("trails", M["rail_t"], parent=e, coll=ground_coll)
    for s in (-0.75, 0.75):
        camp.rail(g, -R + 0.03, R - 0.03, s, 0.02, None)
    g.flush()
    # orta göbek kapağı, kilit kolları
    g = Geo("pivot", M["rust"], bevel=0.008, seg=1, parent=e, coll=ground_coll)
    g.cyl((0, 0, 0.03), (0, 0, 0.062), 0.42, n=36)
    for k in range(10):
        t = 2 * PI * k / 10; g.use(M["steel_old"]).cyl((0.34 * math.cos(t), 0.34 * math.sin(t), 0.06), (0.34 * math.cos(t), 0.34 * math.sin(t), 0.085), 0.022, n=6)
    g.flush()
    g = Geo("lever", M["rust_dk"], bevel=0.006, seg=1, parent=e)        # çevirme vinci: kısa, köprünün ucunda
    x, y = R - 0.85, 1.35
    g.box(x, y, 0.32, 0.34, 0.26, 0.55); g.cyl((x, y - 0.2, 0.52), (x, y + 0.26, 0.52), 0.035, n=10); g.use(M["rust"]).cyl((x, y - 0.17, 0.52), (x, y - 0.13, 0.52), 0.24, n=24)
    g.use(M["rust_dk"]).beam((x, y + 0.24, 0.52), (x + 0.30, y + 0.26, 0.40), 0.03, 0.04); g.use(M["wood_dk"]).cyl((x + 0.3, y + 0.24, 0.40), (x + 0.3, y + 0.44, 0.40), 0.024, n=8)
    g.flush()
    return e


# ------------------------------------------------------------------ duvarlar
def arch_fn(ops, top=None, seed=3):
    """Kemerli açıklıkları olan duvar alanı. ops: (x0, x1, z0, omuz)."""
    def f(U, V):
        d = np.full(U.shape, 9.0)
        for (a, b, z0, sh) in ops:
            c, r = (a + b) / 2, (b - a) / 2
            rect = np.maximum(np.maximum(a - U, U - b), np.maximum(z0 - V, V - sh)); arc = np.where(V >= sh, np.hypot(U - c, V - sh) - r, 9.0); d = np.minimum(d, np.minimum(rect, arc))
        if top is not None:
            d = np.minimum(d, top(U) + (fbm(U, V, 2.6, 4, seed) - 0.5) * 0.5 + (fbm(U, V, 9.0, 3, seed + 1) - 0.5) * 0.12 - V)
        return d
    return f


def arch_trim(M, a, b, z0, sh, y, rs, dep=0.10, sill=True):
    """Tuğla kemer sırası, taş denizlik."""
    c, r = (a + b) / 2, (b - a) / 2; g = Geo("arch", M["brick_v"], bevel=0.006, seg=1); n = max(9, int(PI * r / 0.088))
    for i in range(n):
        t = PI * (i + 0.5) / n; d = Vector((math.cos(t), 0, math.sin(t))); p = Vector((c, y, sh)) + d * (r + 0.115)
        g.box(p.x, y + dep / 2 - 0.02 + rs.gauss(0, 0.004), p.z, 0.225, dep, 0.074, Matrix.Rotation(-t, 3, "Y"))
    z = z0 + 0.04
    while z < sh:
        for s, x in ((-1, a), (1, b)):
            w = 0.225 if int((z - z0) / 0.078) % 4 < 2 else 0.13
            g.box(x + s * w / 2, y + dep / 2 - 0.02 + rs.gauss(0, 0.003), z, w, dep, 0.068)
        z += 0.078
    if sill:
        g.use(M["coping"]).box(c, y + 0.09, z0 - 0.05, b - a + 0.34, 0.30, 0.12)
    g.flush()


def pane_frame(M, a, b, z0, sh, y, rs, broken=0.6, lit=0.0):
    """Demir doğramalı fabrika penceresi: küçük camlar, çoğu kırık, kimi sacla kapalı."""
    c, r = (a + b) / 2, (b - a) / 2; g = Geo("sash", M["sash"]); nx = max(3, int((b - a) / 0.30)); zt = sh + r
    top = lambda x: sh + math.sqrt(max(0.0, r * r - (x - c) ** 2))
    for i in range(nx + 1):
        x = a + (b - a) * i / nx; g.box(x, y, (z0 + top(x)) / 2, 0.028 if i % 3 else 0.045, 0.04, max(0.05, top(x) - z0))
    z = z0
    zs = []
    while z < zt:
        hw = r if z <= sh else math.sqrt(max(0.0, r * r - (z - sh) ** 2)); g.box(c, y, z, 2 * hw, 0.034, 0.026); zs.append(z); z += 0.34
    g.flush()
    g = Geo("glassp", M["pane_d"])
    for i in range(nx):
        for k, z in enumerate(zs):
            xm = a + (b - a) * (i + 0.5) / nx
            if z + 0.34 > top(xm):
                continue
            q = rs.random(); w = (b - a) / nx - 0.03
            if q < broken * 0.72:
                if rs.random() < 0.5:         # dipte kalan kırık
                    h = rs.uniform(0.06, 0.2); g.use(M["pane_d"]).poly([(xm - w / 2, y, z + 0.015), (xm + w / 2, y, z + 0.015), (xm + w / 2, y, z + h * rs.uniform(0.3, 1)), (xm + rs.uniform(-0.1, 0.1), y, z + h), (xm - w / 2, y, z + h * rs.uniform(0.2, 1))], Vector((0, 0.004, 0)))
                continue
            g.use(M["tinp"] if q > 0.93 else (M["pane_d"] if q > lit else M["pane_l"])).box(xm, y - 0.005, z + 0.17, w, 0.008, 0.31, Matrix.Rotation(rs.gauss(0, 0.004), 3, "X"))
    g.flush()


def hall(M, x0, x1, y, h, ops, seed, top=None, lit=0.0, thick=0.42):
    """Fabrika salonunun cephesi: tuğla, kemerli pencereler, payandalar, silme."""
    rs = random.Random(seed)
    SK.contour_plate("hall", arch_fn(ops, top, seed), x0, x1, -0.1, h, 0.035, thick, wall_x(y), M["brick"], None, seed, 0.03)
    for (a, b, z0, sh) in ops:
        arch_trim(M, a, b, z0, sh, y, rs)
        pane_frame(M, a + 0.02, b - 0.02, z0, sh, y - 0.17, rs, rs.uniform(0.45, 0.85), lit)
    raw_box((x0 + x1) / 2, y - 1.7, -0.1, x1 - x0 + 1.0, 0.1, h + 0.3, M["dark"])         # içerisi karanlık
    g = Geo("pil", M["brick"], bevel=0.012, seg=1); xs = sorted({x0} | {(ops[i][1] + ops[i + 1][0]) / 2 for i in range(len(ops) - 1)} | {x1})
    for x in xs:
        zt = h if top is None else min(h, float(top(np.array(x))) - 0.1)
        if zt > 0.6:
            g.use(M["brick"]).box(x, y + 0.07, zt / 2, 0.52, 0.18, zt); g.use(M["coping"]).box(x, y + 0.08, 0.16, 0.62, 0.24, 0.32)
    g.flush()
    return rs


def mat_plank(name, asset, tint):
    """Yaya ve teker aşındırmış kalın kalas: her biri ayrı tonda; boz grileşme, birikmiş toz, yağ lekesi, ucu kararmış."""
    b = MB(name); vec = b.node("ShaderNodeTexCoord").outputs["Object"]; g = b.node("ShaderNodeNewGeometry"); isl = g.outputs["Random Per Island"]
    of = b.node("ShaderNodeVectorMath", operation="ADD"); cb = b.node("ShaderNodeCombineXYZ"); b.link(b.math("MULTIPLY", isl, 37.0), cb.inputs[0]); b.link(b.math("MULTIPLY", isl, 91.0), cb.inputs[1]); b.link(vec, of.inputs[0]); b.link(cb.outputs[0], of.inputs[1])
    L = geo._tex(b, of.outputs[0], asset, 1.25, tint)                                     # her kalas dokunun başka yerinden
    k = b.math("ADD", 0.50, b.math("MULTIPLY", b.math("FRACT", b.math("MULTIPLY", isl, 7.31)), 0.95)); c = b.mix(1.0, L["col"], k); c.node.blend_type = "MULTIPLY"
    gy = b.math("MULTIPLY", geo._rng(b, b.math("FRACT", b.math("MULTIPLY", isl, 13.7)), 0.45, 1.0), 0.55); c = b.mix(gy, c, b.mix(0.5, c, (0.175, 0.165, 0.150)))
    n1, n2 = b.noise(vec, 0.75, 7.0, 0.66), b.noise(vec, 3.4, 6.0, 0.62)
    c = b.mix(b.math("MULTIPLY", geo._rng(b, b.math("ADD", n1, b.math("MULTIPLY", b.math("SUBTRACT", n2, 0.5), 0.4)), 0.47, 0.66), 0.72), c, (0.128, 0.104, 0.078))      # toz
    c = b.mix(b.math("MULTIPLY", geo._rng(b, b.noise(vec, 0.95, 6.0, 0.6), 0.57, 0.66), 0.75), c, (0.016, 0.013, 0.011))                                             # yağ
    c = b.mix(b.math("MULTIPLY", geo.ao_mask(b, 0.12), 0.8), c, (0.012, 0.010, 0.008))
    b.set("Base Color", c); b.set("Roughness", b.math("MINIMUM", b.math("MULTIPLY", L["rough"], 1.05), 1.0)); b.bump(b.math("ADD", L["h"], b.math("MULTIPLY", n2, 0.35)), 1.0, 0.016); return b.mat


def works_mats(M):
    """Fabrika cephesinin malzemeleri (gece avlusu ile gündüz kampı paylaşır)."""
    soot = {"asset": "burned_ground_01", "size": 1.8, "tint": (0.30, 0.28, 0.27), "scale": 0.35, "lo": 0.50, "hi": 0.68, "amount": 0.7}
    M["brick"] = mat_layered("es_brick", ("red_brick_03", 0.72, (0.98, 0.80, 0.70)), [
        {"asset": "castle_brick_broken_06", "size": 1.75, "tint": (0.50, 0.52, 0.55), "scale": 0.45, "lo": 0.52, "hi": 0.60, "bump": 1.5},
        {"asset": "worn_mossy_plasterwall", "size": 2.2, "tint": (0.62, 0.60, 0.56), "scale": 0.4, "lo": 0.63, "hi": 0.68, "amount": 0.85}, soot], grime=0.7, normal=1.5)
    M["brick_v"] = mat_pbr("es_brick_v", "hacked_concrete", 0.7, (0.46, 0.24, 0.185), 0.6, normal=1.2)
    M["coping"] = mat_layered("es_coping", ("cracked_concrete_02", 1.9, (0.95, 0.92, 0.86)), [{"asset": "rebar_reinforced_concrete", "size": 1.5, "tint": (0.7, 0.68, 0.64), "scale": 0.7, "lo": 0.60, "hi": 0.66, "bump": 1.6}, soot], grime=0.6)
    M["sash"] = mat_worn("es_sash", (0.055, 0.075, 0.070), ("rusty_metal_04", 1.0, (0.50, 0.38, 0.30)), 0.6, rough=0.8, dust=0.3)
    M["pane_d"] = mat_worn("es_pane", (0.055, 0.066, 0.066), ("dirt", 1.0, (0.5, 0.46, 0.4)), 0.42, edge=0.0, rough=0.22, under_metal=0.0)
    M["pane_l"] = mat_emit("es_pane_l", (1.0, 0.56, 0.24), 0.02, 1.2); M["tinp"] = M["corr_b"]
    M["sign_ink"] = mat_simple("es_ink", (0.014, 0.014, 0.018), 0.5, noise_amt=0.3); M["stencil"] = street.paint_mat("es_stencil", (0.52, 0.50, 0.45), 0.55, 3.0); M["stencil_r"] = street.paint_mat("es_stencil_r", (0.30, 0.02, 0.015), 0.25, 4.0)
    return soot


def materials(MAT, m):
    street.materials(MAT, m, {"burn": [], "rubble": []})
    camp.materials()
    for k, a, z, c in (("chunk2", "hacked_concrete", 0.7, (0.40, 0.37, 0.33)), ("pebble", "hacked_concrete", 0.5, (0.27, 0.245, 0.215))):
        camp.MAT[k] = mat_pbr("camp_" + k, a, z, c, 0.35)
    train.STEP = 24; train.tmats(); M = ride_train.mats(); M.update({"steel_old": train.T["steel_old"], "crust": train.T["crust"], "scraped": train.T["scraped"]})
    M["rail"] = CK.mat_rail_steel() if hasattr(CK, "mat_rail_steel") else M["steel"]
    M["rail_t"] = mat_steel("es_rail_t", (0.30, 0.27, 0.24), 0.42, 0.8)
    soot = works_mats(M)
    M["ringstone"] = mat_layered("es_ring", ("damaged_concrete_floor_02", 1.6, (1.15, 1.16, 1.14)), [{"asset": "cracked_concrete_02", "size": 1.8, "tint": (0.66, 0.64, 0.6), "scale": 0.8, "lo": 0.5, "hi": 0.58}, dict(soot, amount=0.5)], grime=0.55)
    M["rampa"] = mat_layered("es_rampa", ("cracked_concrete_02", 2.6, (0.98, 0.95, 0.89)), [
        {"asset": "concrete_floor_damaged_01", "size": 2.4, "tint": (2.4, 2.36, 2.28), "scale": 0.4, "lo": 0.50, "hi": 0.58}, {"asset": "dirt", "size": 2.2, "tint": (0.85, 0.80, 0.74), "scale": 0.5, "lo": 0.54, "hi": 0.72, "amount": 0.7},
        {"asset": "tarred_gravel", "size": 1.4, "tint": (1.0, 0.97, 0.94), "scale": 0.6, "lo": 0.62, "hi": 0.66, "bump": 1.8}, dict(soot, amount=0.6)], grime=0.5, cracks=[(0.5, 0.018, 0.38), (1.7, 0.009, 0.46)])
    M["deckw"] = mat_plank("es_deckw", "weathered_planks", (1.25, 1.16, 1.06)); M["deckw2"] = mat_plank("es_deckw2", "old_planks_02", (0.80, 0.73, 0.65))
    M["plate_tr"] = mat_layered("es_plate_tr", ("metal_grate_rusty", 0.50, (0.40, 0.375, 0.365)), [{"asset": "rusty_metal_04", "size": 1.2, "tint": (0.42, 0.33, 0.28), "scale": 0.9, "lo": 0.5, "hi": 0.62}, {"asset": "dirt", "size": 1.5, "tint": (0.9, 0.82, 0.72), "scale": 0.8, "lo": 0.5, "hi": 0.72, "amount": 0.7}], grime=0.5, metal=0.3, normal=2.6)
    M["burnt"] = mat_worn("es_burnt", ("burned_ground_01", 1.4, (0.30, 0.28, 0.28)), ("rusty_metal_04", 1.0, (0.50, 0.36, 0.29)), 0.52, rough=0.95, dust=0.4)
    M["burnt_r"] = mat_worn("es_burnt_r", ("rust_coarse_01", 1.2, (0.44, 0.31, 0.25)), ("burned_ground_01", 1.0, (0.34, 0.31, 0.30)), 0.42, rough=0.95, dust=0.5)
    return M


# ------------------------------------------------------------------ savunanların yeri
class Bag:
    """Sonradan kurulan nesneleri toplu taşır."""
    def __enter__(self):
        self.n = len(bpy.data.objects); self.old = set(bpy.data.objects); return self

    def __exit__(self, *a):
        self.new = [o for o in sc.collection.all_objects if o not in self.old and o.parent is None]

    def to(self, name, x, y, z=0.0, rz=0.0, rx=0.0, ry=0.0):
        e = anchor(name, x, y, z, rz, rx, ry)
        for o in self.new:
            o.parent = e
        return e


def cover(x, y, z, seed):
    street.low_cover(x, y, z, None, seed)


def dock(G, M, ST):
    MAT = G["MAT"]; rs = random.Random(31)
    # üst: çatlak beton; kenar taşları
    field("dock", XW, XT, YN, YS, 0.05, lambda X, Y: ZT + (fbm(X, Y, 0.5, 4, 131) - 0.5) * 0.04 + plates(X, Y, 240, 35, 0.016, XW, XT, YN, YS) * S_(fbm(X, Y, 0.35, 3, 61), 0.46, 0.60), M["rampa"], skirt=0.0)
    x = XW
    while x < XT:
        w = min(1.15, XT - x); raw_box(x + w / 2, YS - 0.17 + rs.gauss(0, 0.012), ZT - 0.13, w - 0.012, 0.40, 0.17 + rs.gauss(0, 0.006), M["coping"], rz=rs.gauss(0, 0.004), bev=0.025, coll=ground_coll); x += 1.15
    y = YN
    while y < YS - 0.3:
        w = 1.15
        if not (STAIR_Y[0] - 0.3 < y + w / 2 < STAIR_Y[1] + 0.3):
            raw_box(XT - 0.17, min(y + w / 2, YS - 0.6), ZT - 0.13, 0.40, w - 0.012, 0.17 + rs.gauss(0, 0.006), M["coping"], bev=0.025, coll=ground_coll)
        y += w
    # güney yüzü: kör kemerli tuğla istinat; kemer içleri taş dolgu, birinde demir kapak
    ops = [(-12.2, -10.6, 0.0, 0.36), (-7.35, -5.95, 0.0, 0.42)]
    SK.contour_plate("dock_s", arch_fn(ops, None, 41), XW, XT, -0.15, ZT - 0.10, 0.03, 0.22, wall_x(YS - 0.02), M["brick"], None, 41, 0.02)
    raw_box((XW + XT) / 2, YS - 0.42, -0.15, XT - XW, 0.3, ZT, M["brick"])
    r2 = random.Random(5)
    for (a, b, z0, sh) in ops:
        arch_trim(M, a, b, z0, sh, YS - 0.02, r2, 0.09, False)
    raw_box(XT - 0.06, (YN + YS) / 2, -0.15, 0.12, YS - YN, ZT, M["coping"])
    for x in (-10.0, -7.99, -5.28):       # payanda
        raw_box(x, YS + 0.03, -0.15, 0.62, 0.30, ZT + 0.02, M["brick"], bev=0.015)
    # doğu yüzünde sarkan lastikler
    for y in (-2.3, 4.0, 7.6):
        model("old_tyre", XT + 0.12, y, 0.55, 0.0, 0.95, tilt=(0.0, PI / 2))
    # kalas rampa
    y0, y1 = STAIR_Y; yc, w = (y0 + y1) / 2, y1 - y0; L = math.hypot(XS - XT, ZT); an = math.atan2(ZT, XS - XT)
    g = Geo("ramp", M["deckw"], bevel=0.008, seg=1, coll=ground_coll); n = 5
    for i in range(n):
        yy = y0 + w * (i + 0.5) / n; g.use(M["deckw"] if i % 3 else M["deckw2"]).box((XT + XS) / 2, yy, ZT / 2 - 0.02 + rs.gauss(0, 0.004), L + 0.12 + rs.uniform(-0.05, 0.08), w / n - 0.014, 0.06, Matrix.Rotation(an + rs.gauss(0, 0.003), 3, "Y"))
    for k in range(8):        # kaymaz çıtalar
        t = (k + 0.5) / 8; g.use(M["wood_dk"]).box(XT + (XS - XT) * t, yc, ZT * (1 - t) + 0.028, 0.05, w - 0.1, 0.035, Matrix.Rotation(an, 3, "Y"))
    for s in (-1, 1):
        g.use(M["wood_dk"]).beam((XT - 0.05, yc + s * (w / 2 + 0.03), ZT - 0.12), (XS + 0.02, yc + s * (w / 2 + 0.03), 0.02), 0.07, 0.15)
    g.flush()
    g = Geo("rampleg", M["wood_dk"], bevel=0.008, seg=1)
    for s in (-1, 1):
        g.beam((XT + 0.75, yc + s * 0.6, -0.05), (XT + 0.72, yc + s * 0.6, ZT * 0.60), 0.09, 0.09)
        g.beam((XT + 1.35, yc + s * 0.6, -0.05), (XT + 1.33, yc + s * 0.6, ZT * 0.30), 0.08, 0.08)
    yy = y0 - 0.02                                                        # kuzey yanında ip korkuluk
    for (x, z) in ((XT + 0.15, ZT), (XT + 1.05, ZT * 0.5), (XS - 0.1, 0.05)):
        g.beam((x, yy, z - 0.05), (x + rs.uniform(-0.03, 0.03), yy, z + 0.92), 0.055, 0.055)
    g.flush()
    cable((XT + 0.15, yy, ZT + 0.84), (XT + 1.05, yy, ZT * 0.5 + 0.84), 0.06, 0.012, M["rope"], 10); cable((XT + 1.05, yy, ZT * 0.5 + 0.84), (XS - 0.1, yy, 0.89), 0.05, 0.012, M["rope"], 10)
    # rampanın ucundaki hat tamponu: eğri ray ve travers
    g = Geo("bufstop", M["rust"], bevel=0.0)
    for s in (-0.75, 0.75):
        g.tube([(-3.2, TB + s, 0.10), (-3.9, TB + s, 0.14), (-4.35, TB + s, 0.45), (-4.55, TB + s, 1.05)], 0.045, 8); g.beam((-4.75, TB + s, 0.0), (-4.45, TB + s, 0.85), 0.07, 0.07)
    g.use(M["sleeper"]).box(-4.42, TB, 0.98, 0.20, 2.15, 0.24, 0.01)
    g.flush()


def fort(G, M, ST):
    """Savunanların mevzileri ve eşyası."""
    MAT, OBST, LIGHTS, FXP = G["MAT"], G["OBST"], G["LIGHTS"], G["FXP"]; m = G["m"]; rs = random.Random(57)
    ob = lambda x, y, r: OBST.append({"kind": "circle", "c": [m(x), m(y)], "r": m(r)})
    S = 1.0 / m(1.0)
    cover(G["HERO"][0] * S, G["HERO"][1] * S, ZT, 11)
    for i, ps in enumerate(G["POSTS"]):
        x, y, z = [q * S for q in ps["p"]]
        if ps["kind"] in ("terrace", "line"):
            cover(x, y, z, 80 + i)
        if ps["kind"] != "deck":
            model("ammo_box", x - 0.55, y + 0.5, z, rs.uniform(0, 6))
    # 1. makineli: savaş vagonunun kuyruğunda, döşemede cephane
    x, y, z = [q * S for q in G["NESTS"][0]["p"]]
    # 2. makineli: kazan halkası (kesilmiş lokomotif kazanı) içinde
    x, y, z = [q * S for q in G["NESTS"][1]["p"]]
    g = Geo("bring", M["crust"], bevel=0.0, sharp=50); n = 72; R0, R1, hh = 1.10, 1.075, 0.62
    gap = lambda t: 2.55 < t < 3.75                                  # arkası (batısı) açık: giriş
    for k in range(n):
        t0, t1 = 2 * PI * k / n, 2 * PI * (k + 1) / n
        if gap((t0 + t1) / 2):
            continue
        q = lambda r, t, zz: (x + r * math.cos(t), y + r * math.sin(t), z + zz); e0 = 0.018 * math.sin(t0 * 5 + 1) + 0.012 * math.sin(t0 * 13); e1 = 0.018 * math.sin(t1 * 5 + 1) + 0.012 * math.sin(t1 * 13)
        g.add([q(R0, t0, -0.02), q(R0, t1, -0.02), q(R0, t1, hh + e1), q(R0, t0, hh + e0), q(R1, t0, -0.02), q(R1, t1, -0.02), q(R1, t1, hh + e1), q(R1, t0, hh + e0)], [(0, 1, 2, 3), (5, 4, 7, 6), (3, 2, 6, 7), (1, 0, 4, 5)])
    for k in range(46):
        t = 2 * PI * k / 46
        if not gap(t):
            for zz in (0.08, 0.16, 0.50):
                g.use(M["rust_dk"]).rivet((x + R0 * math.cos(t), y + R0 * math.sin(t), z + zz), (math.cos(t), math.sin(t), 0), 0.021)
    g.flush()
    sandbag_ring(x, y, z, 0.90, -128, 128, 4, None, 101)
    model("ammo_box", x - 0.95, y - 1.05, z, 0.5)
    # havan: iki büyük teker bandajı üst üste, çevresi torba
    x, y, z = [q * S for q in G["NESTS"][2]["p"]]
    raw_box(x, y, 0.0, 1.5, 1.5, 0.05, M["deckw2"], rz=0.2, coll=ground_coll)
    sandbag_ring(x, y, 0.0, 1.0, -165, 165, 3, None, 120)
    model("old_military_crate", x - 0.35, y - 1.5, 0, 0.2, part="_a$"); model("ammo_box", x + 0.45, y - 1.45, 0, 0.9); ob(x, y, 1.05)
    # bombaatar: torba çukur, arkasında ray destekli kalas
    x, y, z = [q * S for q in G["NESTS"][3]["p"]]
    raw_box(x, y, 0.0, 1.5, 1.5, 0.05, M["deckw2"], rz=-0.15, coll=ground_coll)
    sandbag_ring(x, y, 0.0, 0.98, -160, 160, 3, None, 122)
    model("old_military_crate", x - 0.35, y + 1.45, 0, 0.1, part="_a$"); model("ammo_box", x + 0.5, y + 1.5, 0, 0.4); ob(x, y, 1.05)
    # kahramanın yanı: telsiz masası, sandıklar
    model("wooden_military_crate", -7.35, -1.55, ZT, 0.1); model("vintage_radio_transceiver", -7.35, -1.5, ZT + 0.46, -1.2, 0.9); model("ammo_box", -7.15, 0.55, ZT, 1.2); model("ammo_box", -7.25, 0.58, ZT + 0.19, 1.0)
    model("wooden_military_crate", -7.7, 3.05, ZT, 1.55); model("wooden_military_crate", -7.65, 3.65, ZT, 1.5); model("wooden_military_crate", -7.7, 3.3, ZT + 0.46, 1.7)
    model("metal_jerrycan_green", -6.9, 4.75, ZT, 0.4); model("metal_jerrycan", -7.15, 4.85, ZT, 0.9); model("medical_box", -8.2, -0.3, ZT, 0.2); model("portable_generator", -8.35, 1.3, ZT, 1.5)
    model("propane_tank", -8.45, 4.35, ZT, 0.0); model("hand_truck", -9.0, 2.35, ZT, 2.6); model("metal_toolbox", -8.5, 2.5, ZT, 0.6)
    # yerden sökülmüş rayla traverslerden istif (kör noktayı kapatır)
    g = Geo("stack", M["sleeper"], bevel=0.015, seg=1)
    for k in range(3):
        for i in range(4 - k):
            g.box(-3.55, 7.95 + 0.0 * k + i * 0.0 + (i - (3 - k) / 2) * 0.27, 0.075 + k * 0.145, 2.2 + rs.uniform(-0.1, 0.1), 0.25, 0.135, rs.gauss(0, 0.02))
    g.flush()
    # ateş varili
    fz = SK.burn_drum(-2.85, -0.75, SK.drum_mats()); FXP.append({"kind": "fire", "p": [m(-2.85), m(-0.75), m(fz)], "s": 0.42, "drum": True}); LIGHTS.append((m(-2.85), m(-0.75), m(1.22), (1.0, 0.47, 0.15), 420, "fire")); ob(-2.85, -0.75, 0.38)
    # tahta yol
    g = Geo("path", M["deckw2"], bevel=0.008, seg=1, coll=ground_coll)
    for k in range(7):
        g.box(XS + 0.18 + k * 0.21, 2.4 + rs.uniform(-0.05, 0.05), 0.05, 0.16, 1.05, 0.035, rs.uniform(-0.08, 0.08))
    g.flush()


def hut(G, M, ST):
    """Barınak: dingillerinden sökülmüş yük vagonu kasası, soba borusu, branda sundurma."""
    MAT, LIGHTS, FXP, m = G["MAT"], G["LIGHTS"], G["FXP"], G["m"]; x, y, L = HUT; z = ZT - 0.98
    e = anchor("hut", x, y, z, 0.012)
    inf = stock.freight(M, L, parent=e, seed=23, mat=M["wood_red"], H=1.95, opening=1.45, door_shift=1.35, wheels=False)
    stock.roof(M, L, inf["W"], inf["zt"], inf["rise"], M["corr_b"], parent=e, seed=8, vents=1)
    stock.stovepipe(M, -1.5, -0.4, inf["zt"] + 0.25, 1.1, parent=e)
    raw_box(x, y + 1.62, ZT - 0.01, 1.5, 0.75, 0.09, M["deckw2"], coll=ground_coll)
    LIGHTS.append((m(x + 0.1), m(y + 0.4), m(ZT + 1.45), (1.0, 0.60, 0.28), 90, "lamp"))
    model("wooden_stool_01", x + 1.9, y + 1.7, ZT, 0.5); model("wooden_bucket_01", x - 1.3, y + 1.65, ZT, 0.0)
    text("ATÖLYE 3", x - 1.65, y + 1.33, ZT + 1.35, 0.30, M["stencil"], "BlackOpsOne.ttf")


def coal_stage(G, M, ST):
    """Kömür kulesi: tuğla gövde, kalas güverte, döküm oluğu; üstünde kömür ve nişancının torba siperi."""
    m, OBST, LIGHTS, FXP = G["m"], G["OBST"], G["LIGHTS"], G["FXP"]; x0, x1, y0, y1, zt = COAL; rs = random.Random(91)
    ops = [(-9.55, -8.45, ZT + 0.0, ZT + 0.50)]
    SK.contour_plate("coal_s", arch_fn(ops, None, 51), x0, x1, ZT - 0.05, zt - 0.16, 0.03, 0.40, wall_x(y1 - 0.02), M["brick"], None, 51, 0.02); arch_trim(M, *ops[0], y1 - 0.02, rs, 0.09, False)
    raw_box(-9.0, y1 - 0.42, ZT - 0.05, 1.2, 0.06, 1.25, M["plate_tr"])                               # demir kapak
    raw_box((x0 + x1) / 2, (y0 + y1) / 2 - 0.25, ZT - 0.05, x1 - x0 - 0.05, y1 - y0 - 0.55, zt - ZT - 0.10, M["brick"])
    for x in (x1 - 0.24, -10.0):
        raw_box(x, y1 + 0.02, -0.15, 0.50, 0.24, zt, M["brick"], bev=0.015)
    raw_box((x0 + x1) / 2, y1 - 0.08, zt - 0.20, x1 - x0 + 0.1, 0.34, 0.12, M["coping"], bev=0.02)
    g = Geo("cdeck", M["deckw"], bevel=0.008, seg=1, coll=ground_coll); x = x0
    while x < x1:
        w = rs.uniform(0.17, 0.23); g.use(M["deckw"] if rs.random() < 0.7 else M["deckw2"]).box(x + w / 2, (y0 + y1) / 2, zt - 0.035 + rs.gauss(0, 0.004), w - 0.012, y1 - y0 + 0.16 + rs.uniform(-0.05, 0.08), 0.07, rs.gauss(0, 0.004)); x += w
    g.flush()
    g = Geo("cbeam", M["wood_dk"], bevel=0.01, seg=1)
    for y in (y0 + 0.1, y1 - 0.25):
        g.box((x0 + x1) / 2, y, zt - 0.12, x1 - x0 + 0.12, 0.16, 0.14)
    g.flush()
    # kömür: güvertenin batısında
    camp.mound(-12.4, 6.5, 1.15, 0.75, M["coal"], 7, (1.0, 1.15), 46, camp.lumps(M["coal"], 0.05, 0.16), coll=None) if False else heap_coal(M, -11.4, 6.6, 1.15, 0.66, 5, zt)
    # nişancının siperi
    px, py = -8.45, 6.75
    sandbag_wall(px + 0.52, py, zt, 1.75, 6, PI / 2, None, 141); sandbag_wall(px + 0.05, py + 1.05, zt, 1.0, 4, 0.12, None, 142); sandbag_wall(px + 0.05, py - 1.05, zt, 0.9, 4, -0.1, None, 143)
    model("ammo_box", px - 0.7, py + 0.6, zt, 0.4); model("wooden_crate_01", px - 0.95, py - 0.5, zt, 0.2, 0.6)
    # merdiven (doğu yüzü)
    model("wooden_ladder", x1 + 0.28, y0 + 0.55, ZT, PI / 2, 1.0, tilt=(0.0, 0.0))
    text("ESKİŞEHİR", -9.5, y1 + 0.0, ZT + 0.62, 0.42, M["stencil"], "BlackOpsOne.ttf", squeeze=0.75) if False else None
    # ışıldak direği: gövdenin köşesinde
    mast(M, G, x1 - 0.30, y1 - 0.35, zt, 1.95, 0.12, (7.5, 4.0, 0.0), 30000, 46, (0.88, 0.94, 1.0))
    OBST.append({"kind": "wall", "a": [m(x1), m(y0)], "b": [m(x1), m(y1)]})


def fort2(G, M):
    """Rampa tahkimatı: branda gölgelik, siper boyunca kalas yol, güney kenarda torba ve levha, ikinci ışıldak, telsiz anteni, düzenli cephane."""
    m, LIGHTS, FXP = G["m"], G["LIGHTS"], G["FXP"]; rs = random.Random(83); MAT = G["MAT"]
    # siper boyunca ızgara tahta
    g = Geo("duck", M["deckw2"], bevel=0.007, seg=1, coll=ground_coll)
    y = -4.85
    while y < 8.35:
        if not (STAIR_Y[0] - 0.2 < y < STAIR_Y[1] + 0.2):
            g.use(M["deckw2"] if rs.random() < 0.6 else M["deckw"]).box(-2.30 + rs.gauss(0, 0.012), y, 0.085, 0.86, 0.125, 0.035, rs.gauss(0, 0.02))
        y += 0.165
    for x in (-2.6, -2.0):
        g.use(M["wood_dk"]).box(x, 1.75, 0.045, 0.07, 13.0, 0.06)
    g.flush()
    # güney kenarında torba sırası ve kazan sacından levhalar
    sandbag_wall(-5.95, YS - 0.35, ZT, 1.7, 3, 0.0, None, 231)
    for (x, w, mt, sd) in ((-9.05, 1.15, "plate_b", 1), (-5.62, 0.62, "plate_y", 2)):
        g = Geo("splate", M[mt], bevel=0.004, seg=1); ride_train.plate(g, M, x, YS + 0.045, 0.62, w, 0.92, 1, M[mt], random.Random(sd)); g.flush()
    # branda gölgelik: jeneratör ve sandıkların üstü
    x0, x1, y0, y1, zz = -9.7, -7.55, -0.55, 2.35, ZT + 2.05
    g = Geo("awpost", M["wood_dk"], bevel=0.008, seg=1)
    for (x, y, d) in ((x0, y0, 0.1), (x1, y0, -0.05), (x0, y1, 0.0), (x1, y1, -0.18)):
        g.beam((x, y, ZT - 0.02), (x + rs.gauss(0, 0.02), y, zz + d), 0.07, 0.07)
    g.flush()
    g = Geo("awn", MAT["tarp"], sharp=60); camp.drape(g, [(x0 - 0.12, y0 - 0.1, zz + 0.12), (x1 + 0.12, y0 - 0.1, zz - 0.02), (x1 + 0.12, y1 + 0.1, zz - 0.16), (x0 - 0.12, y1 + 0.1, zz + 0.02)], 0.16, 0.022, 40, 40, 5, 0.12); g.flush()
    # düzenli cephane ve ikinci telsiz: anten direği
    for (n_, x, y, z, r_) in (("wooden_military_crate", -7.05, 1.05, ZT, 0.02), ("wooden_military_crate", -7.05, 1.05, ZT + 0.46, 0.05), ("ammo_box", -7.4, 1.75, ZT, 0.1), ("ammo_box", -7.12, 1.75, ZT, 0.0), ("ammo_box", -7.26, 1.75, ZT + 0.19, 0.05),
                              ("ammo_box", -3.0, -4.6, 0.0, 0.2), ("ammo_box", -3.0, 7.35, 0.0, 1.3), ("metal_jerrycan_green", -7.45, 4.8, ZT, 0.5), ("fire_extinguisher", -8.02, 4.35, ZT, 0.4)):
        model(n_, x, y, z, r_)
    ax, ay, az = COAL[1] - 1.75, COAL[2] + 0.30, COAL[4]
    g = Geo("ant", M["steel_old"]); g.cyl((ax, ay, az), (ax, ay, az + 1.5), 0.020, n=8); g.cyl((ax, ay, az + 1.5), (ax + 0.02, ay, az + 2.6), 0.008, n=6)
    for a in (0.3, 2.4, 4.5):
        g.cyl((ax, ay, az + 1.3), (ax + 0.55 * math.cos(a), ay + 0.4 * math.sin(a), az), 0.004, n=4)
    g.flush()
    # siper hattına ikinci ampul dizisi: rampanın alnına asılı
    pts = cable((XT + 0.12, -3.6, ZT + 0.62), (XT + 0.12, 1.3, ZT + 0.62), 0.12, 0.008, M["cable"], 20)
    for k in (5, 14):
        p = pts[k]; cyl_obj("bulb", p.x + 0.02, p.y, p.z - 0.08, 0.028, 0.055, MAT["bulb"]); LIGHTS.append((m(p.x + 0.25), m(p.y), m(p.z - 0.15), (1.0, 0.72, 0.44), 150, "lamp")); FXP.append({"kind": "bulb", "p": [m(p.x), m(p.y), m(p.z - 0.09)], "s": 0.5})
    # güneydoğu köşesinde ikinci ışıldak
    mast(M, G, XT - 0.32, YS - 0.95, ZT, 0.42, 0.05, (4.5, 5.6, 0.0), 11000, 60, (0.92, 0.95, 1.0))


def heap_coal(M, x, y, r, h, seed, z=0.0, sq=(1.0, 1.0)):
    """Kömür yığını: tümsek + ayrı ayrı parlak kırık kömürler."""
    H = lambda px, py: z + h * max(0.0, 1 - ((px - x) ** 2 / sq[0] ** 2 + (py - y) ** 2 / sq[1] ** 2) / r ** 2) ** 1.15
    nz = lambda X, Y: (fbm(X, Y, 2.6, 4, seed) - 0.5) * 0.16
    a, b_ = r * sq[0], r * sq[1]
    def hf(X, Y):
        t = np.clip(1 - ((X - x) ** 2 / a ** 2 + (Y - y) ** 2 / b_ ** 2), 0, 1); return z + h * t ** 1.15 + nz(X, Y) * np.clip(t * 4, 0, 1) - 0.02
    field("coalheap", x - a, x + a, y - b_, y + b_, 0.045, hf, M["coal"], props_coll if False else None)
    rs = np.random.RandomState(seed); n = int(620 * r * r * sq[0] * sq[1]); t, q = rs.uniform(0, 6.28, n), np.sqrt(rs.uniform(0, 1, n)) * 1.12
    px, py = x + np.cos(t) * q * a, y + np.sin(t) * q * b_
    stones_at(px, py, lambda u, v: float(hf(np.array(u), np.array(v))) if z == 0 or ((u - x) / a) ** 2 + ((v - y) / b_) ** 2 < 1 else z - 0.02, (0.05, 0.17), M["coal"], seed + 1)


def mast(M, G, x, y, z0, h, yaw, at, power, size, colr):
    """Çelik boru direk + çift başlı ışıldak; oyunun ışığı buradan çıkar."""
    g = Geo("mast", M["rust_dk"]); g.cyl((x, y, z0), (x, y, z0 + h), 0.032, n=12)
    for a in (0.5, 2.6, 4.7):
        g.cyl((x + 0.40 * math.cos(a), y + 0.40 * math.sin(a), z0), (x, y, z0 + 0.72), 0.014, n=6)
    g.flush()
    cable((x, y, z0 + h), (x - 0.5, y - 0.3, z0 + 0.02), -0.0, 0.009, M["cable"], 8)
    model("flood_lights", x, y, z0 + h, -PI / 2 + yaw, 1.35, part="^flood_lights_floor_double_a")
    SPOTS.append(((x + 0.25, y, z0 + h + 0.25), at, power, size, colr))


def gun_train(G, M):
    """Kuzey hatta "Son Tren"in savaş vagonu (makineli yuvası) ve arkasındaki yük vagonu."""
    m, LIGHTS, FXP = G["m"], G["LIGHTS"], G["FXP"]
    with Bag() as b:
        ride_train.battle_wagon(M); ride_train.freight_wagon(M)
    b.to("guntrain", WDX, TA, 0.0)
    for l in ride_train.LAMPS:
        x, y, z, c, pw, kind = l[:6]; x, y = x + WDX, y + TA
        if kind == "spot":
            a = l[6]; SPOTS.append(((x, y, z), (9.5, -1.6, 0.0) if pw > 10000 else (5.0, -3.6, 0.0), 50000 if pw > 10000 else 9000, 46 if pw > 10000 else 60, c))
        else:
            LIGHTS.append((m(x), m(y), m(z), c, pw, "lamp"))
            if pw > 30:
                FXP.append({"kind": "bulb", "p": [m(x), m(y), m(z)], "s": 0.45})
    # rampadan vagona geçit kalasları
    g = Geo("gangp", M["deckw"], bevel=0.008, seg=1, coll=ground_coll); rs = random.Random(3)
    for i in range(4):
        g.box(-7.35 + i * 0.28, (YN + TA + 1.2) / 2, DECK + 0.02 + rs.gauss(0, 0.004), 0.26, abs(YN - TA - 1.2) + 0.75, 0.05, rs.gauss(0, 0.012))
    g.flush()


def strings(G, M):
    """Rampanın üstünden geçen ampul dizisi: adamlar karanlıkta kalmasın."""
    m, LIGHTS, FXP = G["m"], G["LIGHTS"], G["FXP"]; zz = ZT + 2.5
    posts = [(-7.1, -3.75), (-7.1, 0.95), (-7.1, 5.9)]
    g = Geo("lposts", M["wood_dk"], bevel=0.008, seg=1)
    for (x, y) in posts:
        g.beam((x, y, ZT - 0.05), (x, y, zz + 0.05), 0.075, 0.075)
    g.flush()
    for (a, b_, nb) in ((posts[0], posts[1], 3), (posts[1], posts[2], 3)):
        pts = cable((a[0], a[1], zz), (b_[0], b_[1], zz), 0.28, 0.009, M["cable"], 24)
        for k in range(nb):
            p = pts[int((k + 0.5) / nb * 23)]
            g = Geo("bulbs", M["rust_dk"]); g.cyl((p.x, p.y, p.z), (p.x, p.y, p.z - 0.07), 0.018, n=8); g.cyl((p.x, p.y, p.z - 0.05), (p.x, p.y, p.z - 0.02), 0.11, 0.03, n=16); g.flush()
            cyl_obj("bulb", p.x, p.y, p.z - 0.10, 0.03, 0.06, G["MAT"]["bulb"])
            LIGHTS.append((m(p.x), m(p.y), m(p.z - 0.2), (1.0, 0.72, 0.44), 290, "lamp")); FXP.append({"kind": "bulb", "p": [m(p.x), m(p.y), m(p.z - 0.12)], "s": 0.55})


# ------------------------------------------------------------------ mezarlık: ölü lokomotifler, vagonlar
def wreck_loco(M, x, y, yaw=0.0):
    """Raydan inmiş, pas kabuğu bağlamış buharlı lokomotif ve tenderi (train.py'nin 0. adımı)."""
    train.STEP = 0
    (dx, dy, dz, rx, ry, rz), (tx, ty_, tz, trx, try_, trz) = train.pose(0)
    root = anchor("wloco", x, y, 0.20, yaw)
    B = anchor("wl_body", dx, dy, dz, rz=rz, rx=rx, ry=ry, parent=root); W = anchor("wl_wheels", 0, 0, 0, parent=root); TN = anchor("wl_tender", tx, ty_, tz, rz=trz, rx=trx, ry=try_, parent=root)
    for f in (train.boiler, train.smokebox, train.frame_running, train.cylinders, train.rods):
        f(B)
    train.wheels(W); train.cab(B); train.tender(TN)
    return root


def burnt_boxcar(M, x, y, z, L, seed, tilt=0.0, yaw=0.0, burnt=True, roof=False):
    MM = dict(M)
    if burnt:
        MM.update({"wood_red": M["burnt"], "wood_dk": M["burnt"], "rust_dk": M["burnt_r"], "rust": M["burnt_r"]})
    e = anchor("wbox", x, y, z, yaw, tilt)
    inf = stock.freight(MM, L, parent=e, seed=seed, H=2.0, opening=1.8, door_shift=1.5 if not burnt else 1.2)
    if roof:
        stock.roof(MM, L, inf["W"], inf["zt"], inf["rise"], M["corr_b"], parent=e, seed=seed + 1, vents=0, holes=((0.6, 0.2, 0.55), (-1.6, -0.3, 0.4)))
    else:            # çatı yanmış: yalnız kemer kirişler
        g = Geo("ribs", M["burnt_r"], parent=e)
        for i in range(7):
            xx = -L / 2 + 0.1 + (L - 0.2) * i / 6; g.tube([(xx + 0.05 * math.sin(i * 2.1), yy, inf["zt"] + stock.arch_z(yy, inf["W"], 0.36) - (0.10 if i in (2, 3) else 0.0)) for yy in np.linspace(-1.2, 1.2, 9)], 0.028, 6)
        g.flush()
    return e


def tank_wagon(M, x, y, z, yaw=0.0, tilt=0.0, L=7.4, r=1.08, seed=3):
    """Sarnıç vagonu: perçinli silindir, kuşaklar, kubbe, merdiven; yan yatmış, delik."""
    e = anchor("tankw", x, y, z, yaw, tilt); stock.underframe(M, L, e, None, base=2.1, rnd=random.Random(seed)); rs = random.Random(seed); zc = 1.06 + r + 0.10
    g = Geo("tank", M["plate_tank"], parent=e, sharp=45); n = 48; nu = 40
    dent = [(rs.uniform(-3, 3), rs.uniform(0, 6.28), rs.uniform(0.3, 0.7), rs.uniform(0.05, 0.12)) for _ in range(5)]

    def P_(u, v):
        xx = -L / 2 + 0.35 + (L - 0.7) * u; t = 2 * PI * v; rr = r
        for (dx, dt, dr, dd) in dent:
            q = math.hypot(xx - dx, ((t - dt + PI) % (2 * PI) - PI) * r) / dr; rr -= dd * math.exp(-q * q)
        return (xx, rr * math.cos(t), zc + rr * math.sin(t))
    g.grid(P_, nu, n)
    for s in (-1, 1):
        g.lathe((s * (L / 2 - 0.35), 0, zc), (s, 0, 0), [(0.0, r), (0.06, r * 0.98), (0.14, r * 0.86), (0.20, r * 0.6), (0.235, r * 0.3), (0.245, 0.001)], n, close=False)
    g.use(M["rust_dk"])
    for u in (-2.9, -1.45, 0.0, 1.45, 2.9):
        g.tube([(u, (r + 0.012) * math.cos(t * 2 * PI / 48), zc + (r + 0.012) * math.sin(t * 2 * PI / 48)) for t in range(49)], 0.022, 6)
        for k in range(28):
            t = 2 * PI * k / 28; g.rivet((u + 0.07, (r + 0.004) * math.cos(t), zc + (r + 0.004) * math.sin(t)), (0, math.cos(t), math.sin(t)), 0.017)
    g.use(M["plate_tank"]).lathe((0.2, 0, zc + r - 0.06), (0, 0, 1), [(0, 0.36), (0.30, 0.36), (0.36, 0.33), (0.39, 0.12), (0.39, 0.001)], 32, close=False)
    g.use(M["rust_dk"])
    for sx in (0.9, 1.25):
        g.cyl((sx, r + 0.10, 1.0), (sx, r * 0.55, zc + r * 0.86), 0.015, n=6)
    for k in range(6):
        t = k / 5.5; g.cyl((0.9, r + 0.10 - t * (0.10 + r * 0.45), 1.1 + t * (zc + r * 0.86 - 1.1)), (1.25, r + 0.10 - t * (0.10 + r * 0.45), 1.1 + t * (zc + r * 0.86 - 1.1)), 0.012, n=6)
    for s in (-1, 1):
        for u in (-2.6, 0, 2.6):
            g.box(u, s * 0.8, 1.16, 0.34, 0.5, 0.26)
    g.flush()
    return e


def graveyard(G, M):
    """Arka hat: tender + lokomotif, yanmış yük vagonu, sarnıç."""
    wreck_loco(M, 5.55, TW + 0.02, 0.0)
    burnt_boxcar(M, 19.4, TW - 0.15, 0.08, 5.6, 33, tilt=0.05, yaw=-0.03)
    M["plate_tank"] = mat_worn("es_tank", (0.16, 0.165, 0.15), ("rusty_metal_04", 1.3, (0.52, 0.40, 0.33)), 0.62, edge=0.2, streak=1.0, rough=0.7, metal=0.2, dirt=0.5, dust=0.3)
    tank_wagon(M, 26.6, TW - 0.1, 0.10, 0.04, 0.03)
    # salon: savaş vagonunun arkasında, ucu çökmüş
    ops = [(-12.9 + i * 2.35, -11.45 + i * 2.35, 1.55, 2.75) for i in range(5)]
    hall(M, -14.2, -1.2, HALL_Y, 5.6, ops, 61, lambda u: 5.4 - np.clip(u + 3.4, 0, 9) * 1.55, lit=0.0)
    # arkadaki ikinci salon: kadrajın üst kenarını doldurur
    ops = [(-0.6 + i * 2.7, 1.2 + i * 2.7, 1.5, 3.1) for i in range(12)]
    hall(M, -2.4, XR, -13.6, 5.2, ops, 62, lambda u: 5.0 - 1.9 * np.exp(-((u - 17.5) / 2.6) ** 2))
    text("LOKOMOTİF FABRİKASI", -7.0, HALL_Y + 0.03, 3.95, 0.5, M["stencil"], "BlackOpsOne.ttf", squeeze=0.9)
    RB.heap(-1.0, -9.35, 1.25, 0.85, 301, squash=(0.9, 0.8), planks=2, rebar=2)


def front_row(G, M, H):
    """Öndeki kör hat: teker takımları, sökülmüş kazan, ray ve travers istifi, kömür, devrik vagon. Hepsi alçak: zombileri örtmez."""
    rs = random.Random(71); train.STEP = 0
    x = 1.6
    for k, (fr, gap) in enumerate(((False, 1.62), (False, 1.60), (True, 1.75), (False, 1.7), (False, 1.6))):
        with Bag() as b:
            train.old_wheelset(0, 0, PI / 2 * 0 + rs.gauss(0, 0.05), False, fr and False)
        b.to("ws", x, TF, 0.14, rs.gauss(0, 0.03)); x += gap
    # sökülmüş kazan: takozların üstünde, boruları görünen ağzıyla
    bx, by, r = 13.6, 11.55, 0.74; g = Geo("boilerw", M["crust"], sharp=45); L = 3.7
    dent = [(-0.7, 1.2, 0.5, 0.10), (0.9, 2.0, 0.35, 0.07)]

    def P_(u, v):
        xx = -L / 2 + L * u; t = 2 * PI * v; rr = r
        for (dx, dt, dr, dd) in dent:
            q = math.hypot(xx - dx, ((t - dt + PI) % (2 * PI) - PI) * r) / dr; rr -= dd * math.exp(-q * q)
        return (bx + xx, by + rr * math.cos(t), 0.30 + r + rr * math.sin(t))
    g.grid(P_, 60, 56)
    for u in (-1.75, -0.6, 0.6, 1.75):
        g.use(M["rust_dk"]).tube([(bx + u, by + (r + 0.01) * math.cos(t * 2 * PI / 48), 0.30 + r + (r + 0.01) * math.sin(t * 2 * PI / 48)) for t in range(49)], 0.022, 6)
        for k in range(26):
            t = 2 * PI * k / 26
            for q in (-0.07, 0.07):
                g.rivet((bx + u + q, by + (r + 0.004) * math.cos(t), 0.30 + r + (r + 0.004) * math.sin(t)), (0, math.cos(t), math.sin(t)), 0.017)
    for s in (-1, 1):       # boru aynası ve alev boruları
        g.use(M["burnt_r"]).lathe((bx + s * (L / 2 - 0.1), by, 0.30 + r), (s, 0, 0), [(0, r - 0.02), (0.01, 0.001)], 40, close=False)
        for iy in range(-5, 6):
            for iz in range(-5, 6):
                yy, zz = iy * 0.118 + (iz % 2) * 0.059, iz * 0.105
                if math.hypot(yy, zz) < r - 0.14:
                    g.use(M["rust_dk"]).cyl((bx + s * (L / 2 - 0.09), by + yy, 0.30 + r + zz), (bx + s * (L / 2 - 0.05), by + yy, 0.30 + r + zz), 0.036, n=10); g.use(M["dark"]).cyl((bx + s * (L / 2 - 0.05), by + yy, 0.30 + r + zz), (bx + s * (L / 2 - 0.046), by + yy, 0.30 + r + zz), 0.027, n=10)
    g.flush()
    g = Geo("cribs", M["sleeper"], bevel=0.015, seg=1)
    for u in (-1.2, 1.2):
        g.box(bx + u, by, 0.10, 0.25, 1.9, 0.17, rs.gauss(0, 0.03))
        for s in (-1, 1):
            g.box(bx + u, by + s * 0.62, 0.27, 0.22, 0.3, 0.17, rs.gauss(0, 0.05))
    # ray istifi
    g.flush(); g = Geo("rstack", M["rust"])
    for k in range(3):
        for i in range(6 - k):
            camp.rail(g, -3.6 + rs.uniform(-0.25, 0.25), 0.4 + rs.uniform(-0.3, 0.3), 11.15 + (i - (5 - k) / 2) * 0.17, 0.16 + k * 0.16)
    g.use(M["sleeper"])
    for xx in (-3.1, -0.3):
        g.box(xx, 11.15, 0.08, 0.2, 1.5, 0.15)
    g.flush()
    # travers istifi
    g = Geo("sstack", M["sleeper"], bevel=0.016, seg=1)
    for k in range(4):
        for i in range(6 - (k > 2)):
            if k % 2 == 0:
                g.box(-7.6, 11.3 + (i - 2.5) * 0.36, 0.09 + k * 0.15, 2.4 + rs.uniform(-0.1, 0.1), 0.25, 0.14, rs.gauss(0, 0.02))
            else:
                g.box(-7.6 + (i - 2.5) * 0.42, 11.3, 0.09 + k * 0.15, 0.25, 2.3 + rs.uniform(-0.1, 0.1), 0.14, rs.gauss(0, 0.02))
    g.flush()
    heap_coal(M, 9.9, 12.9, 1.6, 0.85, 9, 0.0, (1.35, 0.85))
    # devrik açık vagon
    e = anchor("tipped", 20.6, 13.0, 1.05, -0.05, -1.48, 0.0)
    stock.underframe(dict(M, rust_dk=M["burnt_r"]), 6.4, e, None, rnd=random.Random(8))
    g = Geo("gond", M["wood_red"], bevel=0.006, seg=1, parent=e)
    for s in (-1, 1):
        for i in range(5):
            if rs.random() < 0.85:
                g.box(rs.uniform(-0.1, 0.1), s * 1.24, 1.12 + i * 0.165, 6.3 - (rs.uniform(0.6, 2.4) if rs.random() < 0.3 else 0), 0.036, 0.155)
        for k in range(7):
            g.use(M["burnt_r"]).box(-3.1 + k * 1.03, s * 1.285, 1.5, 0.07, 0.06, 0.95)
        g.use(M["wood_red"])
    g.box(0, 0, 1.06, 6.35, 2.45, 0.05); g.flush()
    # alçak tuğla duvar kalıntısı
    RB.garden_wall(15.2, 19.0, 9.35, lambda u: 0.62 - 0.42 * np.abs(np.sin(u * 0.9)), 211)
    # gardan sökülmüş emaye levha, ray istifine dayalı
    e = anchor("sign", -1.75, 11.98, 0.03, 0.04, 0.34); sg = Geo("signb", street.painted("es_enamel", (0.60, 0.585, 0.54), 0.36, chip=1.5, dust=0.5), bevel=0.01, parent=e); sg.box(0, 0, 0.36, 3.0, 0.035, 0.66)
    sg.use(M["rust_dk"]); [sg.box(q, -0.035, 0.36, 0.06, 0.03, 0.74) for q in (-1.1, 1.1)]; sg.flush()
    t = text("ESKİŞEHİR", 0.0, 0.034, 0.12, 0.62, M["sign_ink"], "Oswald.ttf", squeeze=1.05, bold=0.006); t.parent = e
    RB.heap(24.3, 10.3, 1.2, 0.55, 302, planks=2, rebar=3); RB.heap(-5.6, 9.75, 0.8, 0.30, 303, squash=(1.3, 0.6), planks=1, rebar=1)
    # ortalıkta: teker takımı, yay paketi, varil, baca parçası
    with Bag() as b:
        train.old_wheelset(0, 0, 0.0, True)
    b.to("wst", 23.8, 8.75, 0.0, 0.9)
    for (n_, xx, yy, r_, s_, t_) in (("Barrel_01", 7.7, 9.3, 1.0, 1.0, (0, 0)), ("Barrel_02", 8.35, 9.15, 2.0, 1.0, (0, 0)), ("rusted_wheel_rim_01", 16.4, 8.7, 0.3, 1.0, (0.2, 0.1)),
                                     ("old_tyre", 0.4, 9.2, 0.6, 1.0, (0, 0)), ("industrial_storage_cart", 25.0, -8.2, 0.7, 1.0, (0.05, 0)), ("tool_cart", 16.6, -8.3, 2.2, 1.0, (0, 0)), ("wooden_crate_02", 1.2, -8.35, 0.5, 1.0, (0, 0)),
                                     ("sledgehammer_01", 11.3, 9.0, 1.1, 1.0, (PI / 2, 0)), ("metal_trash_can", 14.9, 8.95, 0.2, 1.0, (PI / 2, 0.2))):
        model(n_, xx, yy, H(xx, yy) + (0.28 if n_ == "barrel_03" else 0.0), r_, s_, t_)


def yard(G, M, H):
    """Zombilerin yürüdüğü alan: hepsi yere yakın. Kan, ot, taş, döküntü, iki demir engel."""
    MAT = G["MAT"]; st = mat_ballast(); rs = random.Random(15)
    inb = lambda x, y: math.hypot(x - TT[0], y - TT[1]) > TT[2] + 0.55 and not (x < XT + 0.1 and YN - 0.2 < y < YS + 0.1)
    gravel(H, 620000, 8, lambda x, y: inb(x, y) * (0.95 * H.m("bal", x, y) ** 1.6 * (1 - 0.9 * H.m("wet", x, y))), (0.028, 0.062), st, (-14.0, 27.0, -12.5, 13.5))
    gravel(H, 26000, 18, lambda x, y: inb(x, y) * (1 - H.m("conc", x, y)) * (1 - H.m("wet", x, y)) * 0.35, (0.018, 0.055), st)
    gravel(H, 9000, 28, lambda x, y: inb(x, y) * max(H.m("gravel", x, y), 0.10 + 0.25 * H.m("conc", x, y)), (0.025, 0.10), RB.mat_conc())
    gr = lambda x, y: inb(x, y) * H.m("grass", x, y) * (1 - H.m("wet", x, y))
    edge = lambda y: 0.30 + 0.70 * min(1.0, abs(y - 0.5) / 7.5)             # orta şerit seyrek: ayaklar görünür
    steppe(H, 34000, lambda x, y: gr(x, y) * edge(y), (0.09, 0.30), 41)
    steppe(H, 5200, lambda x, y: inb(x, y) * (0.22 * H.m("bal", x, y) + 0.10 * H.m("conc", x, y)) * edge(y), (0.06, 0.18), 42)
    # döner köprünün çember derzlerinde ve tahta aralarında
    rr = random.Random(43); pts = [(TT[0] + (TT[2] + 0.02 + 0.52 * rr.choice((0, 1))) * math.cos(t), TT[1] + (TT[2] + 0.02 + 0.52 * rr.choice((0, 1))) * math.sin(t)) for t in [rr.uniform(0, 6.283) for _ in range(150)]]
    steppe(lambda x, y: -0.02, 0, None, (0.07, 0.24), 44, pts)
    scatter(H, "weed_plant_02", 500, lambda x, y: gr(x, y) * 0.4 * edge(y), (0.9, 1.6), 43, 0.1, 0.0, True)
    scatter(H, "shrub_02", 26, lambda x, y: gr(x, y) * (abs(y) > 8.8), (0.35, 0.65), 46, 0.1, 0.02)
    scatter(H, "dry_branches_medium_01", 24, lambda x, y: inb(x, y) * 0.5 * (abs(y) > 5), (0.5, 0.9), 47, 0.1, 0.0, True)
    for (x, y, r, a, sd) in ((6.4, -3.4, 0.62, 0.4, 1), (3.2, 2.9, 0.5, 2.0, 2), (17.2, 0.4, 0.7, -0.3, 3), (12.6, -5.3, 0.45, 1.1, 4), (19.4, 6.0, 0.62, 0.2, 5), (22.6, -3.6, 0.5, 2.8, 6), (9.0, 3.6, 0.5, 0.9, 7), (12.4, -1.6, 0.42, 1.7, 8)):
        z = 0.052 if math.hypot(x - TT[0], y - TT[1]) < TT[2] else H(x, y) + 0.02
        street.blood_stain(x, y, z, r, a, sd, (0.30, 0.175, 0.155))
    # raydan kaynatılmış tank engelleri: yolun iki kenarında
    for (x, y, s, sd) in ((5.6, 7.9, 1.0, 5), (20.4, 8.1, 0.95, 6), (3.0, -8.15, 0.95, 7)):
        RB.hedgehog(x, y, H(x, y), s, sd)
    for (x, y, r, h, sd) in ((14.7, -7.95, 0.75, 0.24, 311), (24.0, 0.2, 0.7, 0.18, 312), (0.9, 7.8, 0.55, 0.16, 313)):
        RB.heap(x, y, r, h, sd, planks=0, rebar=1)
    # döküntü
    for (n_, x, y, r_, s_, t_) in (("wooden_crate_01", 6.6, -7.9, 0.4, 0.8, (0, 0)), ("can_rusted", 4.6, -1.0, 0.2, 1.0, (PI / 2, 0)), ("crowbar_01", 2.4, -4.4, 0.9, 1.0, (0, 0)), ("pipe_wrench", 17.9, -5.1, 0.4, 1.0, (0, 0)),
                                   ("metal_jerrycan", 21.9, 2.0, 0.7, 1.0, (PI / 2, 0.0)), ("trashbag", 16.0, 8.1, 0.3, 1.0, (0, 0)), ("cardboard_box_01", 1.9, 5.9, 2.0, 0.9, (0.1, 0.05)), ("wooden_bucket_02", 22.4, -7.6, 0.4, 1.0, (PI / 2, 0.2))):
        model(n_, x, y, H(x, y), r_, s_, t_)
    g = Geo("loose", M["rust"])           # yerde ray parçası, boru, bağlantı çubuğu
    camp.rail(g, 0.0, 0.01, 0, -5)
    g.cyl((17.8, -7.2, 0.10), (20.2, -7.6, 0.12), 0.055, n=14); g.cyl((18.3, -7.75, 0.09), (20.4, -7.25, 0.24), 0.040, n=12); g.flush()
    train.T["crust"]; g = Geo("rodl", M["crust"], bevel=0.0); train.rod_loose(g, (5.2, -5.05, 0.10), (7.4, -4.75, 0.09), M["crust"], 0.05); g.flush()


def build(G):
    m = G["m"]; MAT = G["MAT"]; ST = G["STAGE"]
    street.STAGE = ST; del SPOTS[:]
    M = materials(MAT, m); camp.KIT = ruins.Kit(G, 911); camp.KIT.xmax = 99.0
    H = ground()
    for i, (p, q, live, sd) in enumerate(LINES):
        track(M, p, q, live, sd)
    turntable(M)
    dock(G, M, ST); hut(G, M, ST); coal_stage(G, M, ST); fort(G, M, ST); strings(G, M)
    if ST:
        fort2(G, M)
    gun_train(G, M)
    graveyard(G, M); front_row(G, M, H); yard(G, M, H)
    SPOTS.append(((27.5, -5.0, 6.0), (20.0, 1.0, 0.0), 17000, 80, (0.55, 0.66, 1.0), 1.0, 1.5))        # uzak uçta soğuk pus ışığı
    for k in ("rust", "wood", "soil"):
        MAT.setdefault(k, M.get(k))
