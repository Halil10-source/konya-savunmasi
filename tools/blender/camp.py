"""Gündüz üssü: bombalanmış garın arkasındaki manevra sahası, sağ kalanların kampı (durağan sahne, tren hariç).

Koordinatlar yerel metre (geo.py): x raylar boyunca (ekranda sağa ve hafif aşağı), y kameraya, z yukarı.
Yerleşim LAY sözlüğünde; build() sahneyi kurar, ateş/duman/lamba noktalarını FXP'ye, kişi duraklarını SPOTS'a yazar.
Zemin tek yükseklik ağıdır: çamur yolları (ayak izi, tekerlek izi), su birikintisi çukurları, balast sırtları."""
import math, os, random
import numpy as np
import bpy
from mathutils import Vector, Matrix, Euler
from common import *
from geo import *
from geo import _rng, _tex
import ruins
import stock

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "ui", "fonts")
T1 = 5.3            # tren hattı (y)
T2 = -9.8           # arka hat (y)
WALL_Y = -13.2      # gar arka cephesinin ön yüzü
PLAT_Y = -11.45     # peron kenarı
PLAT_Z = 0.8
LAY = {
    "kogus": {"x0": -11.4, "x1": -5.2, "y": -4.3, "h": 3.6},
    "revir": {"x0": -2.4, "x1": 2.0, "y0": -9.3, "y1": -5.9, "h": 2.75},
    "atolye": {"x0": 5.5, "x1": 10.7, "y0": -6.9, "y1": -3.7, "h": 3.1},
    "depo": {"x0": 4.6, "x1": 10.6, "y": T2, "h": 3.3},
    "silahhane": {"x0": -9.7, "x1": -7.26, "y0": 9.3, "y1": 12.3, "h": 2.6},
}
FIRE = (-2.5, -3.3)
WATER = (13.4, -2.4)
PATHS = [   # (noktalar, genişlik m, derinlik)
    ([(-24, 2.0), (-17, 0.4), (-12.6, -0.8), (-7.5, -1.5), (-4.6, -1.7), (-1, -1.6), (1.6, -2.6), (4.6, -2.4), (8.5, -2.2), (11.3, -1.0), (12.3, 2.0), (12.6, 5.3), (12.0, 8.2)], 1.5, 0.05),
    ([(12.0, 8.2), (8.0, 9.0), (3.0, 8.9), (-2.0, 8.6), (-6.0, 8.3), (-10.5, 7.9), (-16, 8.6), (-24, 9.6)], 1.4, 0.05),
    ([(1.6, -2.6), (0.6, -4.2), (0.0, -5.6)], 1.1, 0.04),
    ([(3.6, -2.7), (3.6, -5.5), (4.4, -7.6), (7.4, -7.8), (10.9, -7.7), (13.0, -5.6), (12.6, -3.8), (11.3, -1.0)], 1.0, 0.04),
    ([(-5.8, 8.3), (-6.2, 11.0), (-7.6, 13.3), (-9, 13.6)], 1.0, 0.04),
    ([(-4.6, -1.7), (-4.2, -5.6), (-6.0, -7.8), (-12, -8.0), (-18, -6.6)], 0.9, 0.035),
    ([(4.0, 9.0), (4.6, 11.5), (4.4, 16)], 1.0, 0.035),
    ([(-14.0, -0.6), (-13.6, 3.0), (-14.0, 8.4)], 1.0, 0.04),
]
PUDDLES = [(1.9, -4.6, 0.95, 0.6, 0.3), (-7.0, 0.3, 1.3, 0.55, 0.2), (12.9, -0.2, 0.9, 0.55, 0.9), (-3.2, 10.4, 1.25, 0.6, -0.2), (6.6, 10.6, 1.0, 0.5, 0.2),
           (14.6, 8.2, 1.2, 0.6, 0.1), (-13.6, -2.6, 1.0, 0.6, 0.4), (-12.6, 9.6, 1.1, 0.5, 0.1), (3.0, -7.9, 0.7, 0.4, 0.1), (-15.5, 2.2, 1.1, 0.5, 0.2),
           (15.8, 1.6, 0.9, 0.5, 0.5), (-0.4, 13.6, 1.1, 0.5, 0.1), (17.5, 5.6, 1.1, 0.4, 0.2)]
ASH = [(FIRE[0], FIRE[1], 1.5), (5.2, -3.2, 1.0), (-13.5, -9.0, 3.5), (14.8, -9.0, 1.6), (9.6, 11.2, 1.0), (1.0, -11.5, 1.8)]
OIL = [(3.0, 5.3, 2.4), (7.5, 5.3, 2.2), (-3.0, 5.3, 2.0), (7.8, -4.4, 1.7), (0.5, 7.6, 1.0), (6.0, 7.9, 0.9)]

MAT = {}
FXP, SPOTS, LAMPS = [], {}, []
KIT = None      # ruins.Kit (moloz, ot): build() kurar, train.py de kullanır
RR = random.Random(77)


# ------------------------------------------------------------------ malzeme takımı
def materials():
    M = MAT
    M["rust"] = mat_worn("c_rust", ("rusty_metal_02", 1.4, (0.72, 0.56, 0.46)), ("rust_coarse_01", 1.1, (0.7, 0.52, 0.42)), 0.45, rough=0.85, bump=0.7)
    M["rust_dk"] = mat_worn("c_rust_dk", ("rusty_metal_02", 1.1, (0.4, 0.31, 0.27)), ("rust_coarse_01", 0.9, (0.42, 0.3, 0.25)), 0.4, rough=0.85, bump=0.7, dust=0.35)
    M["iron"] = mat_worn("c_iron", (0.035, 0.036, 0.038), amount=0.42, rough=0.55, metal=0.4, dust=0.25)
    M["steel"] = mat_steel("c_steel", stain=0.7)
    M["corr_a"] = mat_worn("c_corr_a", (0.34, 0.35, 0.35), ("rusty_corrugated_iron", 1.3, (0.75, 0.6, 0.5)), 0.42, streak=0.7, rough=0.55, metal=0.5, dust=0.3)
    M["corr_b"] = mat_worn("c_corr_b", ("rusty_metal_02", 1.2, (0.62, 0.46, 0.37)), ("rust_coarse_01", 1.2, (0.55, 0.38, 0.3)), 0.4, streak=0.6, rough=0.85, dust=0.3)
    M["corr_c"] = mat_worn("c_corr_c", (0.10, 0.17, 0.17), ("rusty_metal_02", 1.2, (0.7, 0.52, 0.42)), 0.48, streak=0.7, rough=0.6, metal=0.2, dust=0.3)
    M["green"] = mat_worn("c_green", (0.075, 0.105, 0.06), amount=0.38, streak=0.6, rough=0.6, dust=0.25)
    M["blue"] = mat_worn("c_blue", (0.045, 0.11, 0.17), ("rusty_metal_02", 1.2, (0.7, 0.5, 0.4)), 0.42, streak=0.8, rough=0.55, dust=0.3)
    M["redp"] = mat_worn("c_redp", (0.26, 0.035, 0.025), amount=0.35, rough=0.55, dust=0.2)
    M["white"] = mat_worn("c_white", (0.5, 0.49, 0.45), amount=0.3, streak=0.6, rough=0.6, dust=0.1)
    M["yellow"] = mat_worn("c_yellow", (0.45, 0.28, 0.03), amount=0.4, rough=0.6, dust=0.2)
    M["wood"] = mat_wood("c_wood", "weathered_planks", 1.4, (0.8, 0.74, 0.68), dirt=0.5)
    M["wood_dk"] = mat_wood("c_wood_dk", "old_planks_02", 1.2, (0.42, 0.36, 0.31), dirt=0.5, moss=0.35)
    M["plank"] = mat_wood("c_plank", "old_planks_02", 1.3, (0.8, 0.73, 0.65), dirt=0.45)
    M["wood_new"] = mat_wood("c_wood_new", "rough_wood", 1.1, (0.95, 0.78, 0.55), dirt=0.3)
    M["osb"] = mat_wood("c_osb", "oriented_strand_board", 1.2, (0.75, 0.66, 0.52), dirt=0.5, bump=0.3)
    M["sleeper"] = mat_wood("c_sleeper", "rough_wood", 1.0, (0.33, 0.26, 0.21), dirt=0.6, moss=0.4)
    M["wood_green"] = mat_wood("c_wgreen", "weathered_plank_siding", 1.6, (0.62, 0.55, 0.48), dirt=0.55, paint=(0.085, 0.135, 0.085), paint_amt=0.62)
    M["wood_cream"] = mat_wood("c_wcream", "weathered_plank_siding", 1.6, (0.6, 0.52, 0.44), dirt=0.6, paint=(0.42, 0.37, 0.27), paint_amt=0.62)
    M["wood_red"] = mat_wood("c_wred", "weathered_planks", 1.5, (0.62, 0.53, 0.46), dirt=0.55, paint=(0.22, 0.06, 0.035), paint_amt=0.6)
    M["canvas"] = mat_cloth("c_canvas", (0.125, 0.125, 0.075), dirt=0.6, folds=0.6)
    M["canvas2"] = mat_cloth("c_canvas2", (0.19, 0.165, 0.11), dirt=0.6, folds=0.6)
    M["tarp_blue"] = mat_cloth("c_tarp_b", (0.05, 0.088, 0.125), "rough_linen", 0.5, dirt=0.95, rough=0.6, folds=0.8)
    M["tarp_green"] = mat_cloth("c_tarp_g", (0.06, 0.085, 0.045), "rough_linen", 0.5, dirt=0.55, rough=0.65, folds=0.8)
    M["blanket_r"] = mat_cloth("c_blr", (0.22, 0.05, 0.04), "knitted_fleece", 0.5, folds=0.5)
    M["blanket_g"] = mat_cloth("c_blg", (0.12, 0.13, 0.125), "caban", 0.5, folds=0.5)
    M["cloth_w"] = mat_cloth("c_clw", (0.52, 0.5, 0.45), "rough_linen", 0.5, dirt=0.45, folds=0.5)
    M["cloth_b"] = mat_cloth("c_clb", (0.09, 0.12, 0.19), "denim_fabric", 0.4, dirt=0.4, folds=0.5)
    M["sand"] = mat_cloth("c_sand", (0.26, 0.205, 0.13), "hessian_230", 0.3, dirt=0.55, folds=0.7, bump=0.9)
    M["sand2"] = mat_cloth("c_sand2", (0.17, 0.16, 0.10), "hessian_230", 0.3, dirt=0.6, folds=0.7, bump=0.9)
    M["felt"] = mat_worn("c_felt", (0.055, 0.054, 0.053), ("bitumen", 1.8, (0.55, 0.52, 0.5)), 0.6, edge=0.2, streak=0.2, rough=0.9, under_metal=0.0, dust=0.55, bump=0.6)
    M["asbestos"] = mat_worn("c_asb", (0.24, 0.235, 0.22), ("concrete_floor_damaged_01", 2.0, (0.42, 0.42, 0.36)), 0.5, rough=0.9, under_metal=0.0, dust=0.3)
    M["concrete"] = mat_layered("c_concrete", ("concrete_floor_worn_001", 2.6, (1.0, 0.97, 0.92)), [
        {"asset": "concrete_floor_damaged_01", "size": 2.0, "tint": (0.62, 0.6, 0.56), "scale": 0.6, "lo": 0.48, "hi": 0.6},
        {"asset": "dirt", "size": 2.0, "tint": (0.6, 0.53, 0.46), "scale": 0.5, "lo": 0.5, "hi": 0.62, "cavity": 1.0},
        {"asset": "worn_mossy_plasterwall", "size": 2.0, "tint": (0.6, 0.62, 0.5), "scale": 0.45, "lo": 0.58, "hi": 0.68}], grime=0.6, puddles=(0.5, 0.66, 0.7))
    M["stone"] = mat_layered("c_stone", ("old_sandstone_02", 2.2, (0.56, 0.60, 0.64)), [
        {"asset": "damaged_plaster", "size": 2.0, "tint": (0.72, 0.68, 0.6), "scale": 0.4, "lo": 0.5, "hi": 0.6},
        {"asset": "broken_brick_wall", "size": 1.8, "tint": (0.62, 0.5, 0.44), "scale": 0.38, "lo": 0.62, "hi": 0.66, "bump": 1.5},
        {"asset": "worn_mossy_plasterwall", "size": 2.0, "tint": (0.45, 0.45, 0.36), "scale": 0.5, "lo": 0.6, "hi": 0.7}], grime=0.8)
    M["brickcore"] = mat_pbr("c_brickcore", "broken_brick_wall", 1.6, (0.62, 0.48, 0.41), 0.5, normal=1.6)
    M["dark"] = mat_flat("c_dark", (0.012, 0.011, 0.01), 0.95)
    M["glass"] = mat_worn("c_glass", (0.03, 0.034, 0.036), ("dirt", 1.0, (0.5, 0.45, 0.4)), 0.35, edge=0.1, rough=0.18, under_metal=0.0)
    M["rubber"] = mat_flat("c_rubber", (0.018, 0.017, 0.016), 0.85)
    M["cable"] = mat_flat("cable", (0.012, 0.012, 0.012), 0.6)
    M["rope"] = mat_flat("c_rope", (0.2, 0.16, 0.1), 0.95, scale=40)
    M["coal"] = mat_coal()
    M["warm"] = mat_flat("c_warm", (1.0, 0.52, 0.18), 0.5, emit=7.0, var=0.1)
    M["bulb"] = mat_flat("c_bulb", (1.0, 0.68, 0.34), 0.5, emit=30.0, var=0.0)
    M["ember"] = mat_fire()
    M["soil"] = mat_pbr("c_soil", "brown_mud_leaves_01", 1.6, (0.5, 0.44, 0.38), 0.4)
    M["paint_w"] = mat_paint("c_paint_w", (0.62, 0.6, 0.54))
    M["paint_r"] = mat_paint("c_paint_r", (0.42, 0.03, 0.02), 0.75)
    M["paint_b"] = mat_paint("c_paint_b", (0.03, 0.03, 0.03), 0.75)
    M["section"] = M["soil"]
    M["grave"] = mat_layered("c_grave", ("brown_mud", 1.1, (0.46, 0.38, 0.31)), [
        {"asset": "brown_mud_rocks_01", "size": 1.0, "tint": (0.42, 0.35, 0.28), "scale": 1.6, "lo": 0.48, "hi": 0.6}], grime=0.4)
    M["paper"] = mat_cloth("c_paper", (0.24, 0.215, 0.175), "rough_linen", 0.5, dirt=0.7, folds=0.4)
    M["print"] = mat_print()
    return M


def mat_print():
    """Çamurdaki ayak ve tekerlek izi: koyu, ıslak, kenarı düzensiz saydamlaşan leke."""
    b = MB("c_print")
    vec = b.node("ShaderNodeTexCoord").outputs["Object"]
    b.set("Base Color", b.mix(b.noise(vec, 9.0, 4.0, 0.6), (0.010, 0.008, 0.006), (0.032, 0.024, 0.017)))
    b.set("Roughness", 0.34)
    b.set("Alpha", b.math("MULTIPLY", _rng(b, b.noise(vec, 5.0, 5.0, 0.65), 0.36, 0.56), 0.72))
    return b.mat


def prints(H):
    """Yollarda bot izleri (sol/sağ, adım 0.7 m) ve el arabası izi."""
    rs = random.Random(907)
    g = Geo("prints", MAT["print"], sharp=80, coll=ground_coll)

    def sole(x, y, a, l=0.29, w=0.052):
        c, s_ = math.cos(a), math.sin(a)
        for (cx, rl, rw) in ((l * 0.17, l * 0.31, w), (-l * 0.33, l * 0.15, w * 0.82)):
            pts = []
            for k in range(10):
                t = 2 * PI * k / 10; u, v = cx + math.cos(t) * rl, math.sin(t) * rw
                px, py = x + c * u - s_ * v, y + s_ * u + c * v; pts.append((px, py, H(px, py) + 0.012))
            g.add(pts, [tuple(range(10))])

    def walk(P_, off, back, skip=0.12):
        d_, nxt, side = 0.0, 0.3, 1
        for a, b_ in zip(P_[:-1], P_[1:]):
            L = math.hypot(b_[0] - a[0], b_[1] - a[1]); an = math.atan2(b_[1] - a[1], b_[0] - a[0])
            while nxt <= d_ + L and L > 1e-6:
                t = (nxt - d_) / L; side = -side
                o = off + side * 0.1 + rs.gauss(0, 0.03)
                if rs.random() > skip:
                    sole(a[0] + (b_[0] - a[0]) * t - math.sin(an) * o, a[1] + (b_[1] - a[1]) * t + math.cos(an) * o, an + (PI if back else 0) + side * 0.12 + rs.gauss(0, 0.06))
                nxt += rs.uniform(0.62, 0.76)
            d_ += L
    for (p, w, d) in PATHS:
        P_ = smooth_path(p)
        for k in range(5 if w > 1.3 else 3):
            walk(P_, rs.uniform(-0.42, 0.42) * w, rs.random() < 0.5, 0.2)
    for k in range(16):      # avluda gelişigüzel izler
        x, y, a = rs.uniform(-4, 6), rs.uniform(-4.6, -1.0), rs.uniform(0, 6.3); q = [(x, y)]
        for j in range(5):
            a += rs.gauss(0, 0.25); x += math.cos(a) * 0.8; y += math.sin(a) * 0.8; q.append((x, y))
        walk(q, 0, False)
    for (p, w, d) in PATHS[:2]:          # el arabası / traktör izi
        P_ = smooth_path(p)
        for o in (-0.5, 0.5):
            for a, b_ in zip(P_[:-1], P_[1:]):
                an = math.atan2(b_[1] - a[1], b_[0] - a[0]); n = max(1, int(math.hypot(b_[0] - a[0], b_[1] - a[1]) / 0.12))
                for j in range(n):
                    if rs.random() < 0.18:
                        continue
                    x, y = a[0] + (b_[0] - a[0]) * j / n - math.sin(an) * o, a[1] + (b_[1] - a[1]) * j / n + math.cos(an) * o
                    c, s_ = math.cos(an), math.sin(an)
                    g.add([(x + c * u - s_ * v, y + s_ * u + c * v, H(x, y) + 0.01) for (u, v) in ((-0.035, -0.06), (0.03, -0.06), (0.05, 0.06), (-0.015, 0.06))], [(0, 1, 2, 3)])
    g.flush()


def mat_coal():
    b = MB("c_coal")
    vec = b.node("ShaderNodeTexCoord").outputs["Object"]
    v = b.node("ShaderNodeTexVoronoi", i_Scale=9.0); b.link(vec, v.inputs["Vector"])
    n = b.noise(vec, 14, 4)
    b.set("Base Color", b.mix(n, (0.006, 0.006, 0.007), (0.035, 0.033, 0.032)))
    b.set("Roughness", 0.42); b.bump(b.math("ADD", v.outputs["Distance"], n), 1.0, 0.05)
    return b.mat


def mat_paint(name, col, cover=0.84):
    """Fırça/şablon boya: aşınmış, saydam kenarlı."""
    b = MB(name)
    vec = b.node("ShaderNodeTexCoord").outputs["Object"]
    n = b.noise(vec, 7.0, 8.0, 0.7)
    th = 0.32 + 0.3 * (1 - cover)
    b.set("Base Color", col); b.set("Roughness", 0.8)
    b.set("Alpha", b.math("MULTIPLY", _r(b, n, th, th + 0.1), 0.92))
    return b.mat


def _r(b, v, a, c):
    nd = b.node("ShaderNodeMapRange"); nd.inputs["From Min"].default_value = a; nd.inputs["From Max"].default_value = c
    b.link(v, nd.inputs[0]); return nd.outputs[0]


_FONTS = {}


def text(s, org, ux, uy, size, mat, font="BlackOpsOne.ttf", jitter=0.0, seed=0, parent=None, coll=None, center=True):
    """Yazı: org başlangıç (ya da orta), ux satır yönü, uy harf üst yönü (yerel metre). jitter: elle yazılmış gibi harf sapması."""
    fn = os.path.join(FONT_DIR, font)
    if fn not in _FONTS:
        _FONTS[fn] = bpy.data.fonts.load(fn)
    rs = random.Random(seed)
    ux, uy = Vector(ux).normalized(), Vector(uy).normalized()
    org = Vector(org)
    objs, w = [], 0.0
    for ch in s:
        if ch == " ":
            w += size * 0.32; continue
        cu = bpy.data.curves.new("txt", "FONT"); cu.body = ch; cu.font = _FONTS[fn]; cu.size = size * (1 + rs.uniform(-1, 1) * jitter * 0.6)
        o = bpy.data.objects.new("txt", cu); link(o, coll or props_coll)
        bpy.context.view_layer.update()
        ww = o.dimensions.x
        objs.append((o, w, rs.uniform(-1, 1) * jitter * 0.35, rs.uniform(-1, 1) * jitter * size * 0.25))
        w += ww + size * 0.08
        cu.materials.append(mat)
    X, Y = Vector((ux.x, -ux.y, ux.z)), Vector((uy.x, -uy.y, uy.z))
    Z = X.cross(Y)
    for (o, dx, a, dy) in objs:
        p = org + ux * (dx - (w / 2 if center else 0)) + uy * dy
        R = Matrix((X, Y, Z)).transposed() @ Matrix.Rotation(a, 3, "Z")
        o.matrix_world = Matrix.Translation((p.x, -p.y, p.z)) @ R.to_4x4()
        if parent is not None:
            o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return w


# ------------------------------------------------------------------ gürültü (numpy)
def _vnoise(x, y, seed):
    rs = np.random.RandomState(seed)
    N = 257
    g = rs.rand(N, N)
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b_ = g[xi % 256, yi % 256], g[(xi + 1) % 256, yi % 256]
    c, d = g[xi % 256, (yi + 1) % 256], g[(xi + 1) % 256, (yi + 1) % 256]
    return (a * (1 - fx) + b_ * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(x, y, scale, octv=5, seed=1):
    s = np.zeros_like(x); a = 1.0; t = 0.0
    for k in range(octv):
        s += a * _vnoise(x * scale * 2 ** k + 31.7 * k, y * scale * 2 ** k + 17.3 * k, seed + k); t += a; a *= 0.5
    return s / t


def _smooth(x, a, b_):
    t = np.clip((x - a) / (b_ - a), 0, 1)
    return t * t * (3 - 2 * t)


def _dist_poly(x, y, pts):
    d = np.full(x.shape, 1e9)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        vx, vy = bx - ax, by - ay
        t = np.clip(((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * vx, y - ay - t * vy))
    return d


def smooth_path(pts, n=8):
    """Catmull-Rom."""
    P_ = [np.array(p, float) for p in pts]
    P_ = [2 * P_[0] - P_[1]] + P_ + [2 * P_[-1] - P_[-2]]
    out = []
    for i in range(1, len(P_) - 2):
        for k in range(n):
            t = k / n
            a, b_, c, d = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
            out.append(tuple(0.5 * (2 * b_ + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (-a + 3 * b_ - 3 * c + d) * t ** 3)))
    out.append(tuple(P_[-2]))
    return out


def in_view(x, y, margin=1.2):
    """Kamera dikdörtgeninin zemindeki izi (m)."""
    c, s = math.cos(ROT), math.sin(ROT)
    X, Y = x * c - y * s, x * s + y * c
    u, v = (X - Y) * A * PX, (X + Y) * A * SE * PX
    mg = margin * PX
    return (abs(u) < 750 + mg) & (v > -330 - mg) & (v < 330 + mg * 3)


# ------------------------------------------------------------------ zemin
def terrain(res=0.045):
    xs = np.arange(-27, 27, res); ys = np.arange(-15.5, 23, res)
    x, y = np.meshgrid(xs, ys, indexing="ij")
    z = (fbm(x, y, 0.22, 4, 3) - 0.5) * 0.12 + (fbm(x, y, 1.6, 5, 9) - 0.5) * 0.05
    # yollar
    mud = np.zeros_like(x); trod = np.zeros_like(x)
    warp = (fbm(x, y, 0.9, 4, 21) - 0.5) * 0.7
    sp = [(smooth_path(p), w, d) for (p, w, d) in PATHS]
    for (pts, w, dp) in sp:
        d = _dist_poly(x, y, pts) + warp
        k = 1 - _smooth(d, w * 0.45, w * 0.95)
        mud = np.maximum(mud, k)
        z -= k * dp
        # el arabası / tekerlek izleri
        d0 = np.abs(np.abs(_dist_poly(x, y, pts)) - 0.33)
        z -= 0.018 * (1 - _smooth(d0, 0.04, 0.11)) * k * (fbm(x, y, 0.5, 3, 44) > 0.5)
    # açık avlu: çiğnenmiş toprak
    yard = 1 - _smooth(np.hypot((x - 1.0) / 6.5, (y + 3.2) / 2.6) + warp * 0.4, 0.7, 1.15)
    yard = np.maximum(yard, 1 - _smooth(np.hypot((x - 3.5) / 8.0, (y - 8.4) / 1.9) + warp * 0.4, 0.7, 1.15))
    mud = np.maximum(mud, yard * 0.75)
    # balast sırtları
    bal = np.zeros_like(x)
    for (ty, hgt) in ((T1, 0.10), (T2, 0.08)):
        d = np.abs(y - ty) + warp * 0.35
        k = 1 - _smooth(d, 1.35, 2.15)
        z = z * (1 - k * 0.8) + k * hgt + k * (fbm(x, y, 7.0, 3, 61) - 0.5) * 0.05
        bal = np.maximum(bal, k)
    k3 = 1 - _smooth(np.abs(y - LAY["kogus"]["y"]) + warp * 0.4, 1.2, 1.9); k3 = k3 * _smooth(x, -16.5, -15.0) * (1 - _smooth(x, -4.8, -3.8))
    z += k3 * 0.05; bal = np.maximum(bal, k3 * 0.85)
    cross = 1 - _smooth(np.abs(x - 12.5) + warp * 0.3, 0.8, 1.4)       # hemzemin geçit: çiğnenmiş
    mud = np.maximum(mud, cross * bal * 0.8)
    # su çukurları
    wet = np.zeros_like(x)
    for (px, py, rx, ry, ang) in PUDDLES:
        c, s = math.cos(ang), math.sin(ang)
        qx, qy = (x - px) * c + (y - py) * s, -(x - px) * s + (y - py) * c
        d = np.hypot(qx / rx, qy / ry) + warp * 1.5 + (fbm(x, y, 2.6, 3, 90) - 0.5) * 0.9
        k = 1 - _smooth(d, 0.35, 1.25)
        z = z * (1 - k * 0.7) - k * 0.105
        wet = np.maximum(wet, 1 - _smooth(d, 0.8, 1.7))
    # ayak izleri: yol boyunca çift yönlü adımlar
    rs = random.Random(5)
    nx, ny = x.shape

    def stamp(px, py, ang, L, W, dep):
        i0, i1 = int((px - 0.3 + 27) / res), int((px + 0.3 + 27) / res) + 1
        j0, j1 = int((py - 0.3 + 15.5) / res), int((py + 0.3 + 15.5) / res) + 1
        if i0 < 0 or j0 < 0 or i1 >= nx or j1 >= ny:
            return
        X, Y = x[i0:i1, j0:j1] - px, y[i0:i1, j0:j1] - py
        c, s = math.cos(ang), math.sin(ang)
        qx, qy = X * c + Y * s, -X * s + Y * c
        r = np.hypot(qx / L, qy / W)
        z[i0:i1, j0:j1] += -dep * (1 - _smooth(r, 0.6, 1.0)) + dep * 0.45 * np.exp(-((r - 1.25) / 0.22) ** 2)
    for (pts, w, dp) in sp:
        acc = 0.0
        for (a, b_) in zip(pts[:-1], pts[1:]):
            dx, dy = b_[0] - a[0], b_[1] - a[1]; L = math.hypot(dx, dy); ang = math.atan2(dy, dx)
            t = 0.0
            while t < L:
                for lane in range(2):
                    off = rs.gauss(0, w * 0.28)
                    if rs.random() < 0.75:
                        px, py = a[0] + dx * t / L - math.sin(ang) * off, a[1] + dy * t / L + math.cos(ang) * off
                        stamp(px, py, ang + rs.gauss(0, 0.25), 0.155, 0.062, rs.uniform(0.018, 0.034))
                t += 0.34
    for k in range(420):
        px, py = rs.gauss(1.0, 4.0), rs.gauss(-3.2, 1.5)
        if rs.random() < 0.45:
            px, py = rs.gauss(3.0, 5.0), rs.gauss(8.4, 0.8)
        stamp(px, py, rs.uniform(0, 6.3), 0.155, 0.062, rs.uniform(0.014, 0.028))
    # çimen/ot, kül, yağ maskeleri
    grass = _smooth(fbm(x, y, 0.35, 5, 71), 0.47, 0.6) * (1 - mud) * (1 - 0.65 * bal) * (1 - wet)
    grass = np.maximum(grass, _smooth(np.abs(y - 1.6), 3.0, 0.5) * 0)
    ash = np.zeros_like(x)
    for (px, py, r) in ASH:
        ash = np.maximum(ash, 1 - _smooth(np.hypot(x - px, y - py) / r + warp * 0.8, 0.45, 1.1))
    oil = np.zeros_like(x)
    for (px, py, r) in OIL:
        oil = np.maximum(oil, 1 - _smooth(np.hypot((x - px) * 0.8, (y - py) * 1.1) / r + warp * 1.0, 0.35, 1.0))
    keep = in_view(x, y)
    idx = -np.ones(x.shape, int); idx[keep] = np.arange(keep.sum())
    vx, vy, vz = x[keep], y[keep], z[keep]
    q = keep[:-1, :-1] & keep[1:, :-1] & keep[1:, 1:] & keep[:-1, 1:]
    fa = np.stack([idx[:-1, :-1][q], idx[:-1, 1:][q], idx[1:, 1:][q], idx[1:, :-1][q]], 1)
    me = bpy.data.meshes.new("terrain")
    me.vertices.add(len(vx)); me.vertices.foreach_set("co", np.stack([vx, -vy, vz], 1).astype(np.float32).ravel())
    me.loops.add(len(fa) * 4); me.loops.foreach_set("vertex_index", fa.astype(np.int32).ravel())
    me.polygons.add(len(fa)); me.polygons.foreach_set("loop_start", np.arange(0, len(fa) * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    for nm, arrs in (("mA", (mud, bal, grass, wet)), ("mB", (ash, oil, yard, bal * 0))):
        at = me.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.stack([a_[keep] for a_ in arrs], 1).astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat_ground())
    new_obj("terrain", me, ground_coll)
    # su yüzeyleri
    g = Geo("water", mat_water(), coll=ground_coll)
    for (px, py, rx, ry, ang) in PUDDLES:
        g.T = Matrix.Translation((px, py, 0)) @ Matrix.Rotation(ang, 4, "Z")
        n = 36
        g.add([(0, 0, -0.062)] + [(math.cos(2 * PI * i / n) * rx * 2.0, math.sin(2 * PI * i / n) * ry * 2.4, -0.062) for i in range(n)],
              [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)])
    g.flush()

    def height(px, py):
        i, j = int((px + 27) / res), int((py + 15.5) / res)
        return float(z[min(max(i, 0), nx - 1), min(max(j, 0), ny - 1)])
    return height, {"mud": mud, "bal": bal, "wet": wet, "res": res}


def mat_water():
    b = MB("water")
    vec = b.node("ShaderNodeTexCoord").outputs["Object"]
    b.set("Base Color", (0.012, 0.011, 0.009)); b.set("Roughness", 0.05); b.set("IOR", 2.1)
    b.set("Alpha", 0.86); b.set("Specular IOR Level", 0.7)
    b.bump(b.noise(vec, 5.0, 2.0), 0.03, 0.01)
    return b.mat


def mat_ground():
    b = MB("ground")
    vec = b.node("ShaderNodeTexCoord").outputs["Object"]

    def attr(nm):
        nd = b.node("ShaderNodeAttribute", attribute_name=nm); s = b.node("ShaderNodeSeparateColor"); b.link(nd.outputs["Color"], s.inputs[0])
        return [s.outputs[0], s.outputs[1], s.outputs[2], nd.outputs["Alpha"]]
    mud, bal, grass, wet = attr("mA")
    ash, oil, yard, _ = attr("mB")
    from common import _tex_layer
    base = _tex_layer(b, vec, "brown_mud_rocks_01", 2.0, (0.92, 0.84, 0.74))
    dirt = _tex_layer(b, vec, "brown_mud", 2.3, (0.74, 0.68, 0.6), 0.6)
    gr = _tex_layer(b, vec, "sparse_grass", 1.5, (0.72, 0.78, 1.35), 1.1)
    mu = _tex_layer(b, vec, "brown_mud_02", 2.1, (0.66, 0.56, 0.46), 0.3)
    ba = _tex_layer(b, vec, "leaf_scattered_gravel", 0.9, (0.95, 0.92, 0.9), 0.2)
    bu = _tex_layer(b, vec, "burned_ground_01", 1.8, (0.6, 0.58, 0.56), 0.9)
    n1 = b.noise(vec, 0.55, 6.0, 0.6); n2 = b.noise(vec, 2.6, 6.0, 0.65)

    class S:
        pass
    s = S(); s.c, s.r, s.h = base["col"], base["rough"], base["h"]

    def lay(L, mask, k=0.35, hk=1.0):
        m_ = b.math("ADD", mask, b.math("MULTIPLY", b.math("SUBTRACT", b.math("ADD", L["h"], b.math("MULTIPLY", n2, 0.6)), 0.8), k))
        m_ = _r(b, m_, 0.3, 0.7)
        s.c = b.mix(m_, s.c, L["col"])
        nr = b.node("ShaderNodeMix", data_type="FLOAT"); b.link(m_, nr.inputs[0]); b.link(s.r, nr.inputs[2]); b.link(L["rough"], nr.inputs[3]); s.r = nr.outputs[0]
        nh = b.node("ShaderNodeMix", data_type="FLOAT"); b.link(m_, nh.inputs[0]); b.link(s.h, nh.inputs[2]); b.link(b.math("MULTIPLY", L["h"], hk), nh.inputs[3]); s.h = nh.outputs[0]
        return m_
    lay(dirt, _r(b, n1, 0.3, 0.72), 0.5)
    lay(gr, b.math("MULTIPLY", grass, 0.8), 0.6, 1.4)
    mb = lay(ba, bal, 0.6, 2.2)
    mm = lay(mu, mud, 0.3, 0.9)
    lay(bu, ash, 0.4)
    # pas tozu rayların yanında, yağ lekesi
    s.c = b.mix(b.math("MULTIPLY", b.math("MULTIPLY", bal, _r(b, n1, 0.42, 0.6)), 0.45), s.c, (0.11, 0.05, 0.026))
    oo = _r(b, b.math("ADD", oil, b.math("MULTIPLY", b.math("SUBTRACT", n2, 0.5), 0.8)), 0.4, 0.75)
    s.c = b.mix(b.math("MULTIPLY", oo, 0.72), s.c, (0.014, 0.012, 0.011))
    # büyük ölçekli ton farkı
    g = b.mix(0.55, s.c, b.ramp(b.noise(vec, 0.16, 4), [(0.35, (0.62, 0.6, 0.6)), (0.65, (1.18, 1.12, 1.02))])); g.node.blend_type = "MULTIPLY"; s.c = g
    # ıslaklık: çamurda ve su kenarında koyu + parlak
    wt = b.math("MINIMUM", b.math("ADD", b.math("MULTIPLY", wet, 0.95), b.math("MULTIPLY", mm, _r(b, n1, 0.38, 0.6))), 1.0)
    s.c = b.mix(b.math("MULTIPLY", wt, 0.5), s.c, (0.018, 0.013, 0.009))
    rg = b.math("MULTIPLY", s.r, b.math("SUBTRACT", 1.0, b.math("MULTIPLY", wt, 0.62)))
    rg = b.math("SUBTRACT", rg, b.math("MULTIPLY", oo, 0.3))
    b.set("Base Color", s.c); b.set("Roughness", b.math("MAXIMUM", rg, 0.12))
    b.bump(s.h, 0.85, 0.028)
    return b.mat


# ------------------------------------------------------------------ raylar
RAIL_PROF = [(-0.07, 0), (0.07, 0), (0.07, 0.015), (0.012, 0.03), (0.012, 0.1), (0.036, 0.115), (0.036, 0.15), (-0.036, 0.15), (-0.036, 0.115), (-0.012, 0.1), (-0.012, 0.03), (-0.07, 0.015)]


def rail(g, x0, x1, y, z, bend=None):
    n = max(1, int((x1 - x0) / 1.0))
    vs, fs = [], []
    k = len(RAIL_PROF)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        dy, dz = bend(x) if bend else (0, 0)
        for (a, b_) in RAIL_PROF:
            vs.append((x, y + a + dy, z + b_ + dz))
    for i in range(n):
        for j in range(k):
            j2 = (j + 1) % k
            fs.append((i * k + j, (i + 1) * k + j, (i + 1) * k + j2, i * k + j2))
    fs.append(tuple(range(k))); fs.append(tuple(n * k + j for j in reversed(range(k))))
    g.add(vs, fs)


def ballast(H):
    """Ray aralarında tek tek balast taşı (tek ağ, numpy ile): kenara doğru seyrelir."""
    rs = np.random.RandomState(8)
    P_ = []
    for (ty, x0, x1, n, wd) in ((T1, -26, 27, 19000, 1.75), (T2, -26, 27, 8000, 1.6), (LAY["kogus"]["y"], -15.8, -4.0, 1700, 1.4)):
        x = rs.uniform(x0, x1, n); y = ty + rs.normal(0, wd * 0.62, n)
        k = in_view(x, y, 0.3) & (np.abs(y - ty) < wd * 1.5)
        P_.append(np.stack([x[k], y[k]], 1))
    P_ = np.concatenate(P_)
    base = np.array(_rock(random.Random(4))[0]); faces = [f for f in _rock(random.Random(4))[1]]
    n = len(P_)
    sz = rs.uniform(0.045, 0.095, n)
    a, b_ = rs.uniform(0, 6.28, n), rs.uniform(-0.9, 0.9, n)
    v = np.repeat(base[None], n, 0) * rs.uniform(0.75, 1.25, (n, 1, 3)) * sz[:, None, None]
    ca, sa, cb, sb = np.cos(a)[:, None], np.sin(a)[:, None], np.cos(b_)[:, None], np.sin(b_)[:, None]
    X, Y, Z = v[..., 0], v[..., 1], v[..., 2]
    X, Z = X * cb - Z * sb, X * sb + Z * cb
    X, Y = X * ca - Y * sa, X * sa + Y * ca
    zz = np.array([H(px, py) for (px, py) in P_])
    X += P_[:, :1]; Y += P_[:, 1:]; Z += (zz + sz * 0.22)[:, None]
    vs = np.stack([X, -Y, Z], -1).reshape(-1, 3).astype(np.float32)
    lv, ls, k = [], [], 0
    for f in faces:
        ls.append(k); lv += list(reversed(f)); k += len(f)
    nl, nb = len(lv), len(base)
    me = bpy.data.meshes.new("ballast"); me.vertices.add(len(vs)); me.vertices.foreach_set("co", vs.ravel())
    L = (np.array(lv)[None] + np.arange(n)[:, None] * nb).ravel().astype(np.int32)
    me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L)
    S_ = (np.array(ls)[None] + np.arange(n)[:, None] * nl).ravel().astype(np.int32)
    me.polygons.add(len(S_)); me.polygons.foreach_set("loop_start", S_); me.update(calc_edges=True)
    me.materials.append(mat_stones()); new_obj("ballast", me, ground_coll)


def mat_stones():
    """Balast: taş başına değişen gri-kahve tonu, pas tozu."""
    b = MB("ballast")
    vec = b.node("ShaderNodeTexCoord").outputs["Object"]
    r = b.node("ShaderNodeNewGeometry").outputs["Random Per Island"]
    c = b.ramp(r, [(0.0, (0.03, 0.027, 0.025)), (0.4, (0.085, 0.077, 0.068)), (0.65, (0.125, 0.11, 0.095)), (0.85, (0.085, 0.05, 0.033)), (1.0, (0.2, 0.18, 0.16))])
    b.set("Base Color", b.mix(_r(b, b.noise(vec, 0.9, 4), 0.42, 0.7), c, (0.1, 0.05, 0.03))); b.set("Roughness", 0.85)
    b.bump(b.noise(vec, 40, 4), 0.3, 0.004)
    return b.mat


def tracks(H):
    rs = random.Random(12)
    for (ty, z0, x0, x1, live) in ((T1, 0.07, -26, 27, True), (T2, 0.05, -26, 27, False), (LAY["kogus"]["y"], 0.02, -15.8, -4.2, False)):
        gs = Geo("sleepers", MAT["sleeper"], bevel=0.018, coll=ground_coll)
        gp = Geo("plates", MAT["rust_dk"], coll=ground_coll)
        x = x0
        while x < x1:
            if live or rs.random() > 0.08:
                gs.box(x, ty + rs.gauss(0, 0.03), z0 - 0.03 + rs.gauss(0, 0.008), 0.24, 2.45 + rs.uniform(-0.1, 0.1), 0.15, rs.gauss(0, 0.012 if live else 0.05))
                for s in (-0.75, 0.75):
                    gp.box(x, ty + s, z0 + 0.05, 0.16, 0.26, 0.018)
                    for q in (-0.1, 0.1):
                        gp.cyl((x + 0.03, ty + s + q, z0 + 0.05), (x + 0.03, ty + s + q, z0 + 0.09), 0.016, n=6)
            x += 0.62 + rs.gauss(0, 0.01 if live else 0.03)
        gs.flush(); gp.flush()
        gr = Geo("rails", MAT["rail"] if live else MAT["rust"], coll=ground_coll)
        for s in (-0.75, 0.75):
            if live:
                rail(gr, x0, x1, ty + s, z0 + 0.055)
            else:
                rail(gr, x0, x1, ty + s, z0 + 0.055, bend=lambda x: (0.05 * math.sin(x * 0.7 + s), 0))
        gr.flush()
    ballast(H)
    # sökülmüş ray parçaları ve travers istifleri
    g = Geo("loose_rails", MAT["rust"], coll=ground_coll)
    for (x, y, L, a) in ((14.6, 11.4, 5.0, 0.12), (15.0, 11.75, 4.6, 0.1), (14.4, 12.1, 5.4, 0.15)):
        g.T = Matrix.Translation((x, y, H(x, y) + 0.05)) @ Matrix.Rotation(a, 4, "Z"); rail(g, -L / 2, L / 2, 0, 0)
    g.flush()
    g = Geo("sleeper_stack", MAT["sleeper"], bevel=0.02)
    for k in range(3):
        for j in range(5 - k):
            if k % 2 == 0:
                g.box(16.6, 2.6 + j * 0.3 - 0.6, H(16.6, 2.6) + 0.1 + k * 0.17, 2.4, 0.24, 0.16, rs.gauss(0, 0.03))
            else:
                g.box(15.7 + j * 0.55, 2.6, H(16.6, 2.6) + 0.1 + k * 0.17, 0.24, 2.0, 0.16, rs.gauss(0, 0.03))
    g.flush()


def mat_rail():
    b = MB("c_rail")
    vec = b.node("ShaderNodeTexCoord").outputs["Object"]
    L = _tex(b, vec, "rusty_metal_02", 0.8, (0.34, 0.27, 0.24))
    gn = b.node("ShaderNodeNewGeometry"); sp = b.node("ShaderNodeSeparateXYZ"); b.link(gn.outputs["Normal"], sp.inputs[0])
    sx = b.node("ShaderNodeSeparateXYZ"); b.link(vec, sx.inputs[0])
    top = b.math("MULTIPLY", _r(b, sp.outputs[2], 0.8, 0.95), _r(b, sx.outputs[2], 0.255, 0.265))
    n = b.noise(vec, 1.2, 5)
    shine = b.math("MULTIPLY", top, _r(b, n, 0.3, 0.55))
    b.set("Base Color", b.mix(shine, L["col"], (0.32, 0.29, 0.27))); b.set("Metallic", b.math("MULTIPLY", shine, 0.9))
    b.set("Roughness", b.math("SUBTRACT", 0.88, b.math("MULTIPLY", shine, 0.5)))
    b.bump(L["h"], 0.4, 0.006)
    return b.mat


from geo import _tex


def anchor(name, x, y, z=0.0, rz=0.0, rx=0.0, ry=0.0, parent=None):
    e = bpy.data.objects.new(name, None); link(e)
    e.location = P(x, y, z); e.rotation_euler = (rx, ry, -rz)
    if parent is not None:
        e.parent = parent
    return e


def model(name, x, y, z=0.0, rot=0.0, scale=1.0, tilt=(0.0, 0.0), part=None, sink=0.0, ground=False, parent=None):
    if not has_model(name):
        print("MODEL YOK", name); return None
    o = place_model(name, x * PX, y * PX, z * PX, rot, scale, ground_coll if ground else props_coll, tilt, sink, part)
    if parent is not None:
        o.parent = parent
    return o


def lamp(x, y, z, col=(1.0, 0.6, 0.28), power=60.0, r=0.06):
    """Sıcak iş lambası: gerçek ışık + oyunda salınan parıltı noktası."""
    ld = bpy.data.lights.new("lamp", "POINT"); ld.energy = power; ld.color = col; ld.shadow_soft_size = r
    o = bpy.data.objects.new("lamp", ld); link(o); o.location = P(x, y, z)
    return o


def hang_lamp(x, y, z, drop=0.35, power=60.0, kind="shade", fx=True):
    g = Geo("hang_lamp", MAT["cable"])
    g.tube([(x, y, z + drop), (x, y, z + 0.1)], 0.007, 5)
    g.use(MAT["green"] if kind == "shade" else MAT["iron"])
    if kind == "shade":
        g.lathe((x, y, z + 0.02), (0, 0, 1), [(0, 0.17), (0.05, 0.12), (0.1, 0.04), (0.14, 0.03)], 18, close=False)
    g.use(MAT["bulb"]).ball((x, y, z), 0.035, 8, 6)
    g.flush(solid=0.0)
    lamp(x, y, z - 0.08, power=power)
    if fx:
        FXP.append({"kind": "lamp", "p": [x, y, z], "s": 1.0})


def sandbag(g, x, y, z, a, rs, L=0.62, W=0.34, H=0.17):
    """Yassı, iki ucu büzülmüş kum torbası."""
    old = g.T
    g.T = (old or Matrix.Identity(4)) @ Matrix.Translation((x, y, z)) @ Euler((rs.gauss(0, 0.05), rs.gauss(0, 0.05), a + rs.gauss(0, 0.06))).to_matrix().to_4x4()
    n, m_ = 10, 9
    vs = []
    k1, k2 = rs.uniform(0, 6), rs.uniform(0.85, 1.12)
    for j in range(m_ + 1):
        t = -1 + 2 * j / m_
        env = (1 - abs(t) ** 4.0) ** 0.5 * 0.9 + 0.1
        for i in range(n):
            an = 2 * PI * i / n
            cy, cz = math.cos(an), math.sin(an)
            sy = math.copysign(abs(cy) ** 0.75, cy); sz = math.copysign(abs(cz) ** 0.85, cz)
            wob = 1 + 0.06 * math.sin(3 * an + k1 + t * 4)
            vs.append((t * L / 2 * k2, sy * W / 2 * env * wob, H / 2 + sz * H / 2 * (env * 0.9 + 0.1) * wob - 0.02 * (1 - abs(t)) * (cz > 0)))
    fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m_) for i in range(n)]
    fs += [tuple(reversed(range(n))), tuple(m_ * n + i for i in range(n))]
    g.add(vs, fs)
    g.T = old


def sandbag_wall(pts, rows, seed=1, z=0.0, top_gap=0.0, coll=None, parent=None):
    rs = random.Random(seed)
    g = Geo("sandbags", MAT["sand"], sharp=70, coll=coll, parent=parent)
    path = []
    for (a, b_) in zip(pts[:-1], pts[1:]):
        L = math.hypot(b_[0] - a[0], b_[1] - a[1]); path.append((a, b_, L))
    tot = sum(p[2] for p in path)
    for r in range(rows):
        d = 0.3 + (0.29 if r % 2 else 0.0)
        while d < tot - 0.2:
            q = d
            for (a, b_, L) in path:
                if q <= L:
                    break
                q -= L
            x, y = a[0] + (b_[0] - a[0]) * q / L, a[1] + (b_[1] - a[1]) * q / L
            an = math.atan2(b_[1] - a[1], b_[0] - a[0])
            if not (r == rows - 1 and rs.random() < 0.3 + top_gap):
                g.use(MAT["sand"] if rs.random() < 0.7 else MAT["sand2"])
                sandbag(g, x + rs.gauss(0, 0.015), y + rs.gauss(0, 0.03), z + r * 0.145, an, rs)
            d += 0.57
    g.flush()


def corr_sheet(g, org, ux, uy, w, h, amp=0.022, wave=0.085, bend=0.0, rs=None, torn=0.0):
    """Oluklu sac: org köşe, ux oluklara dik yön (w), uy oluk yönü (h). bend: uç sarkması/kıvrılması."""
    ux, uy = Vector(ux).normalized(), Vector(uy).normalized()
    nz = ux.cross(uy).normalized()
    if nz.z < 0:
        nz = -nz
    rs = rs or RR
    ph = [rs.uniform(0, 6) for _ in range(3)]
    nu = max(8, int(w / wave * 6)); nv = 10
    org = Vector(org)

    def fn(u, v):
        x, y = u * w, v * h
        z = amp * math.sin(2 * PI * x / wave) + 0.014 * math.sin(x * 3 + ph[0]) * math.sin(y * 2 + ph[1])
        z += bend * (max(0.0, v - 0.6) / 0.4) ** 2 * (0.6 + 0.4 * math.sin(u * 3 + ph[2]))
        yy = y - torn * max(0.0, v - 0.85) * (1 + math.sin(u * 17 + ph[0])) * 0.8
        return org + ux * x + uy * yy + nz * z
    g.grid(fn, nu, nv)


def drape(g, corners, sag=0.12, wr=0.02, nu=26, nv=18, seed=1, hem=0.0):
    """Dört köşeden (a-b ön kenar, d-c arka) gerilmiş branda: ortada sarkma, kırışıklar."""
    a, b_, c, d = [Vector(p) for p in corners]
    rs = random.Random(seed); ph = [rs.uniform(0, 6.3) for _ in range(6)]
    nrm = (b_ - a).cross(d - a).normalized()
    if nrm.z < 0:
        nrm = -nrm

    def fn(u, v):
        p = a.lerp(b_, u).lerp(d.lerp(c, u), v)
        s = 4 * u * (1 - u) * 4 * v * (1 - v)
        e = math.sin(PI * u) * (1 - v) + math.sin(PI * u) * v
        p.z -= sag * (0.55 * s + 0.25 * e * abs(2 * v - 1) + 0.2 * math.sin(PI * v) * abs(2 * u - 1))
        w = math.sin(u * 13 + v * 5 + ph[0]) * math.sin(v * 9 - u * 3 + ph[1]) + 0.6 * math.sin(u * 27 + ph[2] + 4 * v) * math.sin(v * 4 + ph[3])
        return p + nrm * wr * w
    g.grid(fn, nu, nv)
    return fn


def rope(p0, p1, sag=0.0, r=0.009, mat=None):
    cable(p0, p1, sag, r, mat or MAT["rope"], n=12 if sag else 2)


def crate(g, x, y, z, sx, sy, sz, a, rs):
    """Çıtalı tahta sandık."""
    old = g.T
    g.T = (old or Matrix.Identity(4)) @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Z")
    t = 0.022
    nz = max(2, int(sz / 0.13))
    for s in (-1, 1):
        for i in range(nz):
            zz = sz * (i + 0.5) / nz
            g.box(0, s * (sy / 2 - t / 2), zz, sx, t, sz / nz - 0.012); g.box(s * (sx / 2 - t / 2), 0, zz, t, sy - 2 * t, sz / nz - 0.012)
        for sx_ in (-1, 1):
            g.box(sx_ * (sx / 2 - 0.05), s * (sy / 2 + t / 2), sz / 2, 0.07, t, sz)
    ny = max(2, int(sy / 0.14))
    for i in range(ny):
        if rs.random() < 0.93:
            g.box(0, -sy / 2 + sy * (i + 0.5) / ny, sz + t / 2, sx + 0.01, sy / ny - 0.01, t)
    g.T = old


def barrel(x, y, z=0.0, mat="rust", fire=False, tipped=None, lid=True, coll=None):
    g = Geo("drum", MAT[mat], coll=coll)
    prof = [(0, 0.27), (0.0, 0.285), (0.02, 0.292), (0.035, 0.285), (0.28, 0.285), (0.295, 0.298), (0.31, 0.285), (0.57, 0.285), (0.585, 0.298), (0.6, 0.285), (0.845, 0.285), (0.86, 0.292), (0.88, 0.285)]
    if tipped is not None:
        g.T = Matrix.Translation((x, y, z + 0.29)) @ Matrix.Rotation(tipped, 4, "Z") @ Matrix.Rotation(PI / 2, 4, "Y") @ Matrix.Translation((0, 0, -0.44))
    else:
        g.T = Matrix.Translation((x, y, z))
    g.lathe((0, 0, 0), (0, 0, 1), prof, 28, close=False)
    g.lathe((0, 0, 0.02), (0, 0, 1), [(0, 0.27), (0.001, 0.0)], 28, close=False)
    if fire:
        g.lathe((0, 0, 0.878), (0, 0, 1), [(0, 0.285), (0.0, 0.262), (-0.3, 0.262)], 28, close=False)
        g.use(MAT["ember"]).lathe((0, 0, 0.62), (0, 0, 1), [(0, 0.26), (0.05, 0.12), (0.07, 0.001)], 14, close=False)
        g.use(MAT["dark"])
        for k in range(9):
            a = k * 0.7 + 0.3; g.box(math.cos(a) * 0.285, math.sin(a) * 0.285, 0.18 + 0.12 * (k % 3), 0.05, 0.05, 0.07, a)
    elif lid:
        g.lathe((0, 0, 0.862), (0, 0, 1), [(0, 0.28), (0.001, 0.0)], 28, close=False)
        g.cyl((0.16, 0.05, 0.862), (0.16, 0.05, 0.885), 0.035, n=10)
    g.flush()
    if fire:
        FXP.append({"kind": "fire", "p": [x, y, z + 0.84], "s": 0.62})
        lamp(x, y, z + 1.15, (1.0, 0.42, 0.12), 160, 0.15)


def log(g, p0, p1, r, rs):
    pts = [Vector(p0).lerp(Vector(p1), k / 5) + Vector((rs.gauss(0, 0.01), rs.gauss(0, 0.01), rs.gauss(0, 0.01))) for k in range(6)]
    g.tube(pts, [r * rs.uniform(0.9, 1.1) for _ in pts], 9)


def mound(x, y, r, h, mat, seed, squash=(1, 1), n=0, chunk=None, rough=0.5, coll=None, nr=14, na=34, smooth=60):
    """Dökme yığın: gürültülü kabuk + üstünde ayrı parçalar (kömür, hurda, toprak)."""
    rs = random.Random(seed)
    g = Geo("mound", mat, sharp=smooth, coll=coll or ground_coll)
    ph = [rs.uniform(0, 6.3) for _ in range(5)]

    def hh(t, a):
        return h * max(0.0, 1 - t ** 1.7) * (1 + 0.18 * math.sin(3 * a + ph[0]) + 0.1 * math.sin(7 * a + ph[1]))
    vs, fs = [], []
    for i in range(nr + 1):
        t = i / nr
        for j in range(na):
            a = 2 * PI * j / na
            rr = r * t * (1 + 0.16 * math.sin(2 * a + ph[2]) + 0.09 * math.sin(5 * a + ph[3]))
            z = hh(t, a) * (1 + rough * rs.uniform(-0.25, 0.25)) if 0 < i < nr else (hh(0, 0) if i == 0 else -0.06)
            vs.append((x + rr * math.cos(a) * squash[0], y + rr * math.sin(a) * squash[1], z))
    fs = [(i * na + j, (i + 1) * na + j, (i + 1) * na + (j + 1) % na, i * na + (j + 1) % na) for i in range(nr) for j in range(na)]
    g.add(vs, fs); g.flush()
    if n and chunk:
        chunk(x, y, r, lambda t, a: hh(t, a), squash, n, rs)


def lumps(mat, smin, smax, coll=None):
    """mound() için iri parça serpici (kömür, taş)."""
    def fn(x, y, r, hh, sq, n, rs):
        g = Geo("lumps", mat, sharp=20, coll=coll or ground_coll)
        for k in range(n):
            t, a = math.sqrt(rs.random()) * 1.08, rs.uniform(0, 6.28)
            s = rs.uniform(smin, smax) * (1.1 - 0.3 * t)
            vs, fs = _rock(rs)
            R = Euler((rs.uniform(0, 6), rs.uniform(0, 6), rs.uniform(0, 6))).to_matrix()
            c = Vector((x + r * t * math.cos(a) * sq[0], y + r * t * math.sin(a) * sq[1], (hh(t, a) if t < 1 else 0.0) + s * 0.2))
            g.add([tuple(c + R @ (Vector(v) * s)) for v in vs], fs)
        g.flush()
    return fn


def _rock(rs):
    """Köşeli taş/kömür parçası: rastgele bozulmuş küp-sekizyüzlü."""
    p = [(sx * rs.uniform(0.3, 0.55), sy * rs.uniform(0.3, 0.55), sz * rs.uniform(0.25, 0.5)) for sz in (-1, 1) for (sx, sy) in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    p += [(0.1 * rs.uniform(-1, 1), 0.1 * rs.uniform(-1, 1), rs.uniform(0.5, 0.65))]
    return p, [(0, 3, 2, 1), (4, 5, 8), (5, 6, 8), (6, 7, 8), (7, 4, 8), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def pallet(g, x, y, z, a, sx=1.2, sy=0.9):
    old = g.T
    g.T = (old or Matrix.Identity(4)) @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Z")
    for q in (-1, 0, 1):
        g.box(0, q * (sy / 2 - 0.05), 0.05, sx, 0.09, 0.09)
    for k in range(7):
        g.box(-sx / 2 + sx * (k + 0.5) / 7, 0, 0.107, sx / 7 - 0.035, sy, 0.02)
    g.T = old


# ------------------------------------------------------------------ koğuş: iki dingilli yolcu vagonu, soba, çamaşır, bank
def kogus(H):
    c = LAY["kogus"]; xc = (c["x0"] + c["x1"]) / 2; L = c["x1"] - c["x0"]
    e = anchor("kogus", xc, c["y"], 0.17, rz=0.0, ry=0.012)
    inf = stock.coach(MAT, L, parent=e, seed=3, win="mixed")
    fn = stock.roof(MAT, L, inf["W"], inf["zt"], inf["rise"], MAT["felt"], parent=e, seed=2, holes=[(1.2, 0.3, 0.5, 0.05)])
    # çatıda yama: branda, lastik, tahta, oluklu sac
    g = Geo("k_tarp", MAT["tarp_blue"], parent=e, sharp=60)
    g.grid(lambda u, v: fn(0.52 + 0.3 * u, 0.16 + 0.95 * v) + Vector((0, 0, 0.035 + 0.012 * math.sin(u * 14 + v * 6) * math.sin(v * 9) - (0.35 * max(0, v - 0.86) / 0.14 if v > 0.86 else 0))), 22, 22)
    g.use(MAT["corr_b"])
    g.grid(lambda u, v: fn(0.17 + 0.16 * u, 0.34 + 0.62 * v) + Vector((0, 0, 0.04 + 0.014 * math.sin(u * 72))), 60, 8)
    g.flush()
    g = Geo("k_roof_wood", MAT["plank"], parent=e, bevel=0.006)
    for (u, v0, v1) in ((0.5, 0.2, 0.92), (0.84, 0.15, 0.95), (0.345, 0.36, 0.95)):
        a, b_ = fn(u, v0), fn(u, v1); m_ = fn(u, (v0 + v1) / 2)
        for (p, q) in ((a, m_), (m_, b_)):
            g.beam(p + Vector((0, 0, 0.07)), q + Vector((0, 0, 0.07)), 0.1, 0.03)
    g.flush()
    for (u, v, s) in ((0.6, 0.62, 1.0), (0.73, 0.4, 0.95), (0.24, 0.6, 1.0)):
        p = fn(u, v); model("old_tyre", p.x, p.y, p.z + 0.1, RR.uniform(0, 6), s, tilt=(PI / 2 + 0.2 * (0.5 - v), 0.0), parent=e)
    p = fn(0.42, 0.42)
    top = stock.stovepipe(MAT, p.x, p.y, p.z, 0.95, parent=e)
    FXP.append({"kind": "smoke", "p": [xc + top.x, c["y"] + top.y, 0.17 + top.z + 0.12], "s": 0.8, "id": "soba"})
    text("KOĞUŞ", (1.02, inf["f"] + 0.022, 2.795), (1, 0, 0), (0, 0, 1), 0.17, MAT["paint_w"], "Oswald-Bold.ttf", 0.25, 4, parent=e)
    lamp(xc - 0.6, c["y"] + 1.75, 2.35, power=9)
    # basamak altı kasa, ayakkabılar, odun istifi, leğen
    f = c["y"] + 1.35
    g = Geo("k_wood", MAT["wood_dk"], bevel=0.008)
    crate(g, c["x0"] + 0.62, f + 0.62, 0.02, 0.8, 0.42, 0.2, 0.05, RR)
    rs = random.Random(8)
    for k in range(34):       # odun istifi (vagonun sağ altı)
        row = k // 9
        log(g.use(MAT["wood_dk"] if k % 3 else MAT["plank"]), (c["x1"] - 2.2 + (k % 9) * 0.115 + 0.055 * (row % 2), f + 0.02, 0.1 + row * 0.1), (c["x1"] - 2.2 + (k % 9) * 0.115 + 0.055 * (row % 2), f + 0.42 + rs.uniform(-0.03, 0.03), 0.1 + row * 0.1), 0.05, rs)
    g.flush()
    model("wooden_axe", c["x1"] - 0.95, f + 0.32, 0.36, 0.4, 1.1, tilt=(0.0, -2.2))
    model("tree_stump_01", c["x1"] - 0.95, f + 0.35, 0.0, 0.6, 0.42)
    model("painted_wooden_bench", c["x0"] + 2.55, f + 0.28, 0.02, 0.0, 1.0)
    model("rubber_boots", c["x0"] + 1.35, f + 0.18, 0.02, 0.4, part=None, scale=0.8)
    model("wooden_bucket_01", c["x0"] + 3.4, f + 0.35, 0.0, 1.0)
    model("pot_enamel_01", c["x0"] + 2.3, f + 0.3, 0.47, 1.0)
    # çamaşır ipi: vagondan direğe
    px, py = c["x0"] - 3.2, c["y"] + 1.9
    g = Geo("k_pole", MAT["wood_dk"], bevel=0.01); g.beam((px, py, -0.2), (px + 0.06, py, 2.5), 0.09, 0.09); g.beam((px - 0.4, py, 2.3), (px + 0.45, py, 2.32), 0.05, 0.05); g.flush()
    a, b_ = Vector((px + 0.05, py, 2.33)), Vector((c["x0"] + 0.02, c["y"] + 1.33, 2.5))
    pts = cable(a, b_, 0.14, 0.007, MAT["rope"], 20)
    clothes(a, b_, 0.14, 5, 31)


def clothes(a, b_, sag, n, seed):
    rs = random.Random(seed)
    cols = ["cloth_w", "cloth_b", "blanket_g", "cloth_w", "canvas2", "blanket_r"]
    g = Geo("laundry", MAT["cloth_w"], sharp=80)
    L = (b_ - a).length
    d = (b_ - a).normalized(); side = Vector((-d.y, d.x, 0))
    pos = 0.22
    for k in range(n):
        w = rs.uniform(0.38, 0.62); h = rs.uniform(0.55, 0.95)
        if pos + w > L - 0.1:
            break
        ph = rs.uniform(0, 6); shirt = rs.random() < 0.45
        g.use(MAT[cols[k % len(cols)]])

        def fn(u, v, pos=pos, w=w, h=h, ph=ph, shirt=shirt):
            t = (pos + w * u) / L
            p = a.lerp(b_, t); p.z -= sag * 4 * t * (1 - t)
            uu = u
            if shirt and v > 0.32:       # gömlek: kollardan sonra daralır
                p = a.lerp(b_, (pos + w * (0.5 + (u - 0.5) * 0.66)) / L); p.z -= sag * 4 * t * (1 - t)
            return p + Vector((0, 0, -h * v)) + side * (0.03 * math.sin(uu * 9 + ph) * (0.3 + v) + 0.05 * v * v)
        g.grid(fn, 14, 10)
        pos += w + rs.uniform(0.06, 0.2)
    g.flush(solid=0.006)


# ------------------------------------------------------------------ kamp ateşi, masa, oturaklar
def campfire(H):
    x, y = FIRE
    model("stone_fire_pit", x, y, 0.0, 0.3, 0.62, ground=False)
    rs = random.Random(3)
    g = Geo("firewood", MAT["dark"], sharp=60)
    for k in range(7):
        a = k * 0.9; log(g, (x + math.cos(a) * 0.3, y + math.sin(a) * 0.3, 0.1), (x + math.cos(a + 2.7) * 0.12, y + math.sin(a + 2.7) * 0.12, 0.28), 0.035, rs)
    g.use(MAT["ember"]).lathe((x, y, 0.06), (0, 0, 1), [(0, 0.27), (0.05, 0.15), (0.07, 0.001)], 14, close=False)
    # sacayak + tencere
    g.use(MAT["iron"])
    ap_ = Vector((x, y, 1.12))
    for k in range(3):
        a = 0.6 + k * 2.09; g.cyl((x + math.cos(a) * 0.62, y + math.sin(a) * 0.62, 0), ap_ + Vector((math.cos(a) * -0.05, math.sin(a) * -0.05, 0.05)), 0.014, n=6)
    g.tube([ap_, (x, y, 0.78)], 0.006, 5)
    g.lathe((x, y, 0.5), (0, 0, 1), [(0, 0.1), (0.02, 0.15), (0.2, 0.17), (0.21, 0.18)], 18, close=False)
    g.tube([(x - 0.17, y, 0.7), (x - 0.1, y, 0.8), (x + 0.1, y, 0.8), (x + 0.17, y, 0.7)], 0.007, 5)
    g.flush()
    FXP.append({"kind": "fire", "p": [x, y, 0.2], "s": 0.85, "id": "kamp"})
    lamp(x, y, 0.62, (1.0, 0.42, 0.12), 260, 0.2)
    # oturaklar: kütükler, kasa, plastik sandalye, tabure
    g = Geo("seat_logs", MAT["wood_dk"], sharp=60)
    log(g, (x - 1.75, y - 0.55, 0.17), (x - 1.35, y + 0.95, 0.17), 0.17, rs)
    log(g, (x - 0.55, y - 1.62, 0.16), (x + 1.0, y - 1.55, 0.16), 0.16, rs)
    g.flush()
    model("plastic_monobloc_chair_01", x + 1.72, y - 0.5, 0.0, 1.9, 1.0)
    model("wooden_crate_02", x + 1.55, y + 0.75, 0.0, 0.5, 0.85)
    model("wooden_stool_01", x - 1.0, y + 1.6, 0.0, 0.2, 0.95)
    model("Lantern_01", x + 1.55, y + 0.72, 0.4, 0.2, 1.1)
    model("metal_jug", x + 0.62, y - 0.52, 0.0, 0.3, 0.9)
    model("can_rusted", x + 0.7, y + 0.5, 0.0, 0.3, 1.0)


# ------------------------------------------------------------------ revir: kızılhaçlı ordu çadırı
def revir(H):
    c = LAY["revir"]; x0, x1, y0, y1 = c["x0"], c["x1"], c["y0"], c["y1"]
    yr = y0 + 1.75; zr = c["h"]; ze = 1.75
    g = Geo("tent", MAT["canvas"], sharp=70)
    rs = random.Random(6)
    xm = [x0, x0 + (x1 - x0) / 2, x1]

    def slope(y_e, sgn):
        def fn(u, v):
            x = x0 + (x1 - x0) * u
            k = 2 * abs((u * 2) % 1.0 - 0.5)          # direkler arasında sarkma
            sg = (1 - k * k)
            y = yr + (y_e - yr) * v
            z = zr + (ze - zr) * v - 0.10 * sg * (1 - v * 0.4) - 0.09 * math.sin(PI * v)
            z += 0.012 * math.sin(u * 40 + v * 3) * v + 0.014 * math.sin(u * 23 + v * 11 + sgn)
            return Vector((x + 0.02 * math.sin(v * 8), y, z))
        return fn
    fr, bk = slope(yr + 1.55, 1), slope(y0, -1)
    g.grid(fr, 48, 20); g.grid(bk, 48, 16)
    # yan duvarlar (üçgen + dik) ve arka duvar
    for (x, op) in ((x0, 0), (x1, 1)):
        def side(u, v, x=x):
            y = y0 + (yr + 1.55 - y0) * u
            zt = zr + (ze - zr) * ((yr - y) / (yr - y0) if y < yr else (y - yr) / 1.55) - 0.09 * math.sin(PI * min(1, abs(y - yr) / 1.6))
            return Vector((x + 0.05 * math.sin(u * 9) * (1 - v) + 0.03 * math.sin(u * 21 + v * 4), y, zt * v + 0.02))
        g.grid(side, 26, 12)
    g.grid(lambda u, v: Vector((x0 + (x1 - x0) * u, y0 + 0.04 * math.sin(u * 30), 0.02 + ze * v)), 40, 6)
    # etek ve ön perdeler (kenara toplanmış)
    for (a, w) in ((x0 + 0.05, 0.55), (x1 - 0.6, 0.55)):
        g.grid(lambda u, v, a=a, w=w: Vector((a + w * u, yr + 1.55 + 0.07 * math.sin(u * 26) * (0.4 + 0.6 * v) - 0.02, 0.04 + (ze - 0.06) * v)), 30, 8)
    # saçak: öne gerilmiş tente
    g.use(MAT["canvas2"])
    ya = y1 + 0.02
    aw = drape(g, [(x0 + 0.35, ya, 2.02), (x1 - 0.5, ya, 2.02), (x1 - 0.1, yr + 1.52, ze + 0.02), (x0 + 0.1, yr + 1.52, ze + 0.02)], 0.13, 0.012, 34, 12, 4)
    # yamalar
    g.use(MAT["canvas2"])
    for (u, v, su, sv) in ((0.13, 0.35, 0.09, 0.22), (0.86, 0.62, 0.08, 0.2)):
        g.grid(lambda a, b_, u=u, v=v, su=su, sv=sv: fr(u + su * a, v + sv * b_) + Vector((0, 0.01, 0.015)), 6, 6)
    g.flush(solid=0.008)
    # kızılhaç: beyaz daire + haç (ön çatı yüzünde)
    g = Geo("tent_mark", MAT["paint_w"], sharp=80)
    uc, vc = 0.5, 0.52
    Lu, Lv = (x1 - x0), math.hypot(1.55, zr - ze)

    def on(px, py, lift):
        return fr(uc + px / Lu, vc - py / Lv) + Vector((0, 0.012 + lift * 0.4, 0.016 + lift))
    n = 28
    ring = [[on(0.56 * r * math.cos(2 * PI * i / n), 0.56 * r * math.sin(2 * PI * i / n), 0.0) for i in range(n)] for r in (0.02, 0.35, 0.7, 1.0)]
    for a, b_ in zip(ring[:-1], ring[1:]):
        k = len(g.v); g.add(a + b_, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)])
    g.use(MAT["paint_r"])
    for (w, h) in ((0.86, 0.27), (0.27, 0.86)):
        g.grid(lambda u, v, w=w, h=h: on((u - 0.5) * w, (0.5 - v) * h, 0.008), 10, 10)
    g.flush()
    # direkler, gergi ipleri, kazıklar
    g = Geo("tent_poles", MAT["wood_dk"], bevel=0.006)
    for x in xm:
        g.cyl((x, yr, 0), (x, yr, zr + 0.12), 0.035, n=8)
    aw_p = [(x0 + 0.35, ya, 2.05), (x1 - 0.5, ya, 2.05), ((x0 + x1) / 2 - 0.05, ya, 1.96)]
    for p in aw_p:
        g.cyl((p[0], p[1], 0), (p[0], p[1], p[2] + 0.06), 0.028, n=8)
    pegs = [(x0 - 0.9, y1 + 0.55), (x1 + 0.55, y1 + 0.75), (x0 - 1.0, y0 + 0.5), (x1 + 0.95, y0 + 1.6)]
    for (px, py) in pegs:
        g.cyl((px, py, -0.1), (px + 0.05, py + 0.04, 0.2), 0.02, n=6)
    g.flush()
    rope(aw_p[0], (pegs[0][0], pegs[0][1], 0.16)); rope(aw_p[1], (pegs[1][0], pegs[1][1], 0.16))
    rope((x0, yr, zr + 0.08), (pegs[2][0], pegs[2][1], 0.16)); rope((x1, yr, zr + 0.08), (pegs[3][0], pegs[3][1], 0.16))
    # içi: branda taban, iki karyola, sedye, serum askısı, ilaç kutuları
    g = Geo("tent_floor", MAT["tarp_green"], sharp=60, coll=ground_coll)
    g.grid(lambda u, v: Vector((x0 + 0.15 + (x1 - x0 - 0.3) * u, y0 + 0.3 + (y1 - y0 - 0.5) * v, 0.045 + 0.012 * math.sin(u * 21) * math.sin(v * 13))), 30, 20); g.flush()
    for (bx, by, a, col) in ((x0 + 0.75, y1 - 1.35, 0.04, "blanket_g"), (x1 - 1.05, y1 - 1.3, -0.05, "blanket_r")):
        model("old_bed_frame", bx, by, 0.05, a, 0.95)
        g = Geo("mattress", MAT["cloth_w"], bevel=0.05, seg=3)
        g.box(bx, by, 0.55, 0.8, 1.75, 0.12, a); g.flush()
        g = Geo("blanket", MAT[col], sharp=80)
        g.grid(lambda u, v, bx=bx, by=by: Vector((bx - 0.46 + 0.92 * u, by - 0.35 + 1.25 * v, 0.63 + 0.025 * math.sin(u * 8 + v * 5) - (0.28 * (abs(u - 0.5) - 0.42) / 0.08 if abs(u - 0.5) > 0.42 else 0))), 24, 16)
        g.use(MAT["cloth_w"]).ball((bx, by - 0.66, 0.67), 0.22, 12, 8, sq=(1.3, 0.75, 0.38)); g.flush(solid=0.012)
    g = Geo("drip", MAT["steel"])     # serum askısı
    dx, dy = x0 + 1.45, y1 - 0.75
    g.cyl((dx, dy, 0.05), (dx, dy, 1.75), 0.012, n=6); g.cyl((dx - 0.14, dy, 1.75), (dx + 0.14, dy, 1.75), 0.009, n=6)
    for a in range(4):
        g.cyl((dx, dy, 0.12), (dx + math.cos(a * 1.57 + 0.6) * 0.24, dy + math.sin(a * 1.57 + 0.6) * 0.24, 0.05), 0.01, n=5)
    g.use(MAT["cloth_w"]).ball((dx - 0.13, dy, 1.58), 0.1, 10, 8, sq=(0.75, 0.35, 1.3)); g.use(MAT["cable"]).tube([(dx - 0.13, dy, 1.46), (dx - 0.18, dy + 0.02, 1.1), (dx - 0.3, dy - 0.2, 0.85), (dx - 0.45, dy - 0.4, 0.68)], 0.005, 5)
    g.flush()
    model("worn_metal_rack", (x0 + x1) / 2 + 0.05, y0 + 1.5, 0.05, PI, 0.85)
    model("medical_box", (x0 + x1) / 2 + 0.02, y1 - 0.62, 0.42, 0.15, 1.0); model("wooden_crate_01", (x0 + x1) / 2 + 0.02, y1 - 0.62, 0.05, 0.05, 1.0)
    model("plastic_container", x1 - 0.32, y1 - 0.35, 0.02, 1.35, 0.75); model("cardboard_box_01", x1 - 0.3, y1 - 0.35, 0.34, 1.3, 0.9)
    model("vintage_crutches_01", x0 + 0.08, y1 - 0.12, 0.0, 0.2, 1.0, tilt=(-0.18, 0.1))
    model("wheelchair_01", x1 + 0.85, y1 - 0.9, 0.0, -0.7, 0.95)
    model("folding_wooden_stool", (x0 + x1) / 2 - 0.5, y1 - 0.25, 0.0, 0.5, 0.95)
    hang_lamp((x0 + x1) / 2 + 0.25, y1 - 0.85, 1.62, 0.2, 38)
    # sedye ayakta, çadıra dayalı
    g = Geo("stretcher", MAT["canvas2"], bevel=0.004)
    g.T = Matrix.Translation((x0 - 0.42, y1 - 1.05, 0.0)) @ Matrix.Rotation(0.0, 4, "Z") @ Matrix.Rotation(-0.28, 4, "Y").inverted()
    g.box(0, 0, 1.0, 0.02, 0.5, 1.6); g.use(MAT["wood_dk"])
    for q in (-0.26, 0.26):
        g.cyl((0, q, 0), (0, q, 2.05), 0.018, n=6)
    g.flush()


# ------------------------------------------------------------------ atölye: yanları açık oluklu sac sundurma
def atolye(H):
    c = LAY["atolye"]; x0, x1, y0, y1 = c["x0"], c["x1"], c["y0"], c["y1"]
    zf, zb = c["h"], 2.35
    rs = random.Random(14)
    g = Geo("shed_frame", MAT["wood_dk"], bevel=0.012)
    xs = [x0, (x0 + x1) / 2 - 0.1, x1]
    for x in xs:
        g.beam((x, y1, -0.2), (x + rs.gauss(0, 0.02), y1, zf - 0.08), 0.13, 0.13); g.beam((x, y0, -0.2), (x, y0, zb - 0.08), 0.12, 0.12)
        g.beam((x, y0 - 0.25, zb - 0.09 - 0.06), (x, y1 + 0.4, zf + 0.02), 0.07, 0.13)
        g.beam((x, y1, zf - 0.75), (x, y1 - 0.65, zf - 0.22), 0.06, 0.07)
    for (y, z) in ((y1, zf - 0.05), (y0, zb - 0.12)):
        g.beam((x0 - 0.25, y, z), (x1 + 0.25, y, z + 0.02), 0.1, 0.13)
    for k in range(5):
        t = k / 4; y = y0 - 0.1 + (y1 + 0.3 - y0 + 0.1) * t; z = zb + (zf - zb) * t + 0.03
        g.beam((x0 - 0.3, y, z), (x1 + 0.3, y, z), 0.05, 0.05)
    g.flush()
    # çatı sacları: bazıları eksik, biri kaymış; altından tezgâh görünür
    sl = Vector((0, y1 + 0.42 - (y0 - 0.3), (zf - zb) * 1.17)); L = sl.length; uy = sl.normalized()
    mats = ["corr_a", "corr_b", "corr_c", "corr_b", "corr_a", "corr_c", "corr_b"]
    w = (x1 - x0 + 0.6) / 7
    for i in range(7):
        g = Geo("shed_sheet", MAT[mats[i]], sharp=60)
        x = x0 - 0.3 + i * w
        zz = zb + 0.05 + 0.008 * (i % 2)
        if i == 3:                       # yarım sac: arka yarı duruyor
            corr_sheet(g, (x, y0 - 0.3, zz), (1, 0, 0), uy, w + 0.05, L * 0.42, rs=rs, torn=0.5)
        elif i == 4:
            corr_sheet(g, (x + 0.05, y0 - 0.3, zz), (1, 0.03, 0), uy, w + 0.02, L * 0.5, rs=rs, torn=0.4)
        elif i == 5:                     # kaymış, ucu kıvrık
            corr_sheet(g, (x + 0.16, y0 + 0.1, zz + 0.05), (1, -0.07, 0), uy, w, L, bend=0.16, rs=rs)
        else:
            corr_sheet(g, (x, y0 - 0.3 + rs.uniform(-0.08, 0.08), zz), (1, 0, 0), uy, w + 0.05, L, bend=rs.uniform(-0.05, 0.05), rs=rs)
        g.flush(solid=0.003)
    g = Geo("shed_tarp", MAT["tarp_green"], sharp=60)
    zr_ = lambda y: zb + (zf - zb) * (y - y0) / (y1 - y0)
    drape(g, [(x0 - 0.35, y1 + 0.5, zr_(y1 + 0.5) + 0.06), (x0 + 1.15, y1 + 0.46, zr_(y1 + 0.46) + 0.07), (x0 + 1.2, y0 + 1.1, zr_(y0 + 1.1) + 0.1), (x0 - 0.3, y0 + 1.0, zr_(y0 + 1.0) + 0.1)], -0.03, 0.02, 24, 24, 9)
    g.grid(lambda u, v: Vector((x0 - 0.35 + 1.5 * u, y1 + 0.5 + 0.04 * math.sin(u * 12), zr_(y1 + 0.5) + 0.06 - 0.38 * v - 0.05 * math.sin(u * 7) * v)), 20, 5)
    g.flush(solid=0.006)
    for (tx, ty) in ((x0 + 0.35, y1 - 0.6), (x0 + 1.9, y0 + 1.0), (x1 - 0.2, y0 + 1.6)):
        model("old_tyre", tx, ty, zr_(ty) + 0.17, rs.uniform(0, 6), 0.95, tilt=(PI / 2 + 0.2, 0.0))
    # arka duvar: karışık tahta, kapı kanadı, sac
    g = Geo("shed_wall", MAT["plank"], bevel=0.006, seg=1)
    x = x0 + 0.05
    while x < x1 - 0.1:
        ww = rs.uniform(0.14, 0.22)
        if rs.random() > 0.07:
            g.use(MAT[rs.choice(["plank", "wood", "wood_dk", "wood_green"])]).box(x + ww / 2, y0 + 0.08 + rs.gauss(0, 0.01), 1.1 + rs.gauss(0, 0.05), ww - 0.012, 0.025, 2.2, Matrix.Rotation(rs.gauss(0, 0.012), 3, "Y"))
        x += ww
    g.use(MAT["wood_dk"]).box((x0 + x1) / 2, y0 + 0.11, 1.5, x1 - x0, 0.04, 0.09); g.box((x0 + x1) / 2, y0 + 0.11, 0.6, x1 - x0, 0.04, 0.09)
    g.flush()
    g = Geo("shed_side", MAT["corr_b"], sharp=60)      # sol yan yarım duvar
    corr_sheet(g, (x0 + 0.02, y0 + 0.1, 0.02), (0, 1, 0), (0, 0, 1), 1.5, 2.1, rs=rs); corr_sheet(g.use(MAT["corr_a"]), (x0 + 0.05, y0 + 1.45, 0.02), (0, 1, 0.03), (0, 0, 1), 0.8, 1.35, rs=rs, torn=0.6); g.flush(solid=0.003)
    # tezgâh (sağ yarıda, açık çatının altında), mengene, matkap, takım panosu
    bx0, bx1, by = x0 + 1.9, x1 - 0.35, y0 + 0.62
    g = Geo("bench", MAT["wood"], bevel=0.01)
    for k in range(4):
        g.box((bx0 + bx1) / 2, by - 0.27 + k * 0.18, 0.86, bx1 - bx0, 0.172, 0.05, rs.gauss(0, 0.003))
    g.use(MAT["wood_dk"])
    for x in (bx0 + 0.08, (bx0 + bx1) / 2, bx1 - 0.08):
        for q in (-0.26, 0.26):
            g.box(x, by + q, 0.42, 0.09, 0.09, 0.84)
    g.box((bx0 + bx1) / 2, by, 0.25, bx1 - bx0, 0.55, 0.03)
    g.flush()
    model("bench_vice_01", bx0 + 0.35, by + 0.22, 0.885, PI, 1.0, part="^bench_vice"); model("drill_press_01", bx1 - 0.4, by - 0.02, 0.885, PI, 0.9)
    model("metal_toolbox", bx0 + 1.1, by - 0.1, 0.885, 0.2, 0.9); model("oil_tin", bx0 + 1.5, by + 0.05, 0.885, 0.4, 1.2); model("small_oil_can_01", bx0 + 1.68, by + 0.16, 0.885, 2.0, 1.1)
    model("adjustable_wrench", bx0 + 0.8, by + 0.15, 0.89, 0.8, 1.2, tilt=(PI / 2, 0)); model("cross_pein_hammer", bx0 + 1.35, by + 0.2, 0.89, 2.0, 1.2, tilt=(PI / 2, 0))
    model("metal_jerrycan", bx0 + 0.5, by, 0.27, 0.2, 0.8); model("wooden_crate_01", bx0 + 1.5, by, 0.27, 0.05, 0.9)
    g = Geo("tools_wall", MAT["iron"], bevel=0.004)       # duvarda asılı takımlar
    for k in range(13):
        x = bx0 + 0.12 + k * 0.2; z = 1.5; ln = rs.uniform(0.22, 0.42)
        kd = k % 4
        g.use(MAT["wood_new"] if kd in (0, 2) else MAT["iron"]).box(x, y0 + 0.15, z - ln / 2, 0.026, 0.02, ln)
        g.use(MAT["iron"])
        if kd == 0:
            g.box(x, y0 + 0.16, z - ln, 0.13, 0.04, 0.045)
        elif kd == 1:
            g.box(x, y0 + 0.155, z - ln, 0.07, 0.02, 0.07); g.box(x, y0 + 0.155, z, 0.06, 0.02, 0.05)
        elif kd == 2:
            g.poly([(x - 0.02, y0 + 0.15, z - ln), (x + 0.02, y0 + 0.15, z - ln), (x + 0.07, y0 + 0.15, z - ln - 0.22), (x - 0.05, y0 + 0.15, z - ln - 0.22)], (0, 0.008, 0))
        else:
            g.tube([(x + math.cos(a) * 0.09, y0 + 0.16, z - 0.12 + math.sin(a) * 0.12) for a in [i * 0.65 for i in range(11)]], 0.012, 5)
    g.flush()
    # örs, kütük, ocak, kaynak arabası, takım dolabı
    ax, ay = x0 + 1.15, y1 - 0.95
    model("tree_stump_01", ax, ay, 0.0, 1.1, 0.4)
    anvil(ax, ay, 0.24)
    barrel(x0 + 0.62, y0 + 0.75, 0.0, "rust_dk", fire=True)
    FXP[-1]["id"] = "ocak"; FXP[-1]["s"] = 0.42
    model("portable_welding_cart", x1 - 0.45, y1 - 0.35, 0.0, 2.4, 0.95)
    model("tool_cart", x0 + 2.75, y1 - 0.75, 0.0, 0.25, 0.9)
    model("industrial_storage_cart", x1 + 0.95, y0 + 0.75, 0.0, 1.45, 0.85)
    model("ladder_sectioned_01", x1 + 0.2, y0 + 1.75, 0.0, PI / 2, 1.05, tilt=(-0.2, 0.0))
    model("old_military_compressor", x0 - 0.65, y0 + 1.0, 0.0, 0.15, 0.9)
    model("small_lpg_tank", x0 - 0.45, y0 + 2.2, 0.0, 0.4, 0.95)
    hang_lamp(x0 + 2.9, y0 + 1.35, 2.05, 0.45, 75); hang_lamp(x0 + 0.95, y1 - 0.6, 2.15, 0.6, 45)
    text("ATÖLYE", (x0 + 3.55, y1 + 0.075, zf - 0.045), (1, 0, 0), (0, 0, 1), 0.2, MAT["paint_w"], "Oswald-Bold.ttf", 0.3, 9)
    g = Geo("sign_board", MAT["wood_dk"], bevel=0.006); g.box(x0 + 3.55, y1 + 0.062, zf - 0.045, 1.25, 0.02, 0.24, Matrix.Rotation(0.02, 3, "Y")); g.flush()
    # hurda yığını (önde sağda) ve lastikler
    scrap_heap(x1 + 1.05, y1 - 0.35, 0.85, 0.42, 5)
    for k in range(4):
        model("old_tyre", x0 - 0.75, y1 + 0.05, 0.09 + k * 0.165, rs.uniform(0, 6), 1.0, tilt=(PI / 2 + rs.gauss(0, 0.03), rs.gauss(0, 0.03)))


def anvil(x, y, z):
    g = Geo("anvil", MAT["iron"], bevel=0.012, seg=2)
    g.T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(0.35, 4, "Z")
    g.box(0, 0, 0.04, 0.3, 0.2, 0.08); g.box(0, 0, 0.12, 0.17, 0.11, 0.1); g.box(0.02, 0, 0.215, 0.36, 0.13, 0.1)
    g.cyl((-0.16, 0, 0.225), (-0.4, 0, 0.245), 0.05, 0.008, 12)
    g.flush()


def scrap_heap(x, y, r, h, seed, coll=None):
    """Hurda: saclar, borular, dişliler, jantlar iç içe."""
    rs = random.Random(seed)
    mound(x, y, r * 0.9, h * 0.55, MAT["rust_dk"], seed, rough=1.0, coll=coll)
    g = Geo("scrap", MAT["rust"], bevel=0.004, seg=1, coll=coll or ground_coll)
    for k in range(46):
        t, a = math.sqrt(rs.random()), rs.uniform(0, 6.28)
        c = Vector((x + r * t * math.cos(a), y + r * t * math.sin(a), h * (1 - t ** 1.6) * rs.uniform(0.5, 1.0) + 0.05))
        R = Euler((rs.uniform(-0.6, 0.6), rs.uniform(-0.6, 0.6), rs.uniform(0, 6.28))).to_matrix()
        g.use(MAT[rs.choice(["rust", "rust", "rust_dk", "iron", "corr_a", "green", "blue"])])
        kd = rs.random()
        if kd < 0.35:
            g.box(c.x, c.y, c.z, rs.uniform(0.2, 0.6), rs.uniform(0.15, 0.4), 0.008, R)
        elif kd < 0.65:
            d = R @ Vector((rs.uniform(0.3, 0.75), 0, 0)); g.cyl(c - d / 2, c + d / 2, rs.uniform(0.015, 0.045), n=8)
        elif kd < 0.8:
            gear(g, c, R, rs.uniform(0.09, 0.2))
        elif kd < 0.9:
            g.beam(c - R @ Vector((0.3, 0, 0)), c + R @ Vector((0.3, 0, 0)), 0.05, 0.05); g.beam(c - R @ Vector((0.3, 0, 0.02)), c + R @ Vector((0.3, 0, 0.02)), 0.012, 0.08)
        else:
            pts = [c + R @ Vector((math.cos(i * 0.9) * 0.1, math.sin(i * 0.9) * 0.1, i * 0.018)) for i in range(16)]; g.tube(pts, 0.012, 6)
    g.flush()


def gear(g, c, R, r, teeth=14, th=0.035):
    n = teeth * 4
    pts = []
    for i in range(n):
        a = 2 * PI * i / n
        rr = r * (1.0 if i % 4 in (0, 1) else 0.86)
        pts.append(c + R @ Vector((math.cos(a) * rr, math.sin(a) * rr, 0)))
    inner = [c + R @ Vector((math.cos(2 * PI * i / n) * r * 0.62, math.sin(2 * PI * i / n) * r * 0.62, 0)) for i in range(n)]
    d = R @ Vector((0, 0, th))
    k = len(g.v)
    vs = pts + [p + d for p in pts] + inner + [p + d for p in inner]
    fs = []
    for i in range(n):
        j = (i + 1) % n
        fs += [(i, j, n + j, n + i), (n + i, n + j, 3 * n + j, 3 * n + i), (2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j), (i, 2 * n + i, 2 * n + j, j)]
    g.add(vs, fs)
    g.cyl(c - d * 0.4, c + d * 1.4, r * 0.25, n=10)
    for q in range(4):
        e = R @ Vector((math.cos(q * PI / 2), math.sin(q * PI / 2), 0)); g.beam(c + d * 0.5 + e * r * 0.2, c + d * 0.5 + e * r * 0.66, 0.03, 0.025)


# ------------------------------------------------------------------ silahhane: yarı açık 10'luk konteyner
def container(cx, cy, W, L, Hh, mat, doors=(1.9, 2.15), z=0.0, rz=0.0, seed=1, name="con", parent=None, dents=2):
    """Uzun ekseni y; kapılar ön yüzde (+y). doors: açılma açısı (radyan), None = kapalı."""
    rs = random.Random(seed)
    e = anchor(name, cx, cy, z, rz=rz, parent=parent)
    g = Geo("con_frame", mat, bevel=0.01, parent=e)
    X, Y = W / 2, L / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box(sx * (X - 0.06), sy * (Y - 0.06), Hh / 2, 0.12, 0.12, Hh)
        g.box(sx * (X - 0.05), 0, 0.08, 0.1, L, 0.16); g.box(sx * (X - 0.04), 0, Hh - 0.05, 0.08, L, 0.1)
    for sy in (-1, 1):
        g.box(0, sy * (Y - 0.05), 0.07, W, 0.1, 0.14); g.box(0, sy * (Y - 0.05), Hh - 0.06, W, 0.1, 0.12)
    g.use(MAT["rust_dk"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            for zz in (0.06, Hh - 0.04):
                g.box(sx * (X - 0.07), sy * (Y - 0.08), zz, 0.17, 0.18, 0.12)
    g.flush()

    def corr(u):       # trapez oluk
        t = (u / 0.26) % 1.0
        return 0.036 * (0 if t < 0.27 else ((t - 0.27) / 0.13 if t < 0.4 else (1 if t < 0.77 else 1 - (t - 0.77) / 0.23)))
    g = Geo("con_skin", mat, sharp=25, parent=e)
    dn = [(rs.uniform(-Y + 0.6, Y - 0.6), rs.uniform(0.6, 1.9), rs.uniform(0.3, 0.55), rs.uniform(0.05, 0.1)) for _ in range(dents)]
    for sx in (-1, 1):
        n = int((L - 0.24) / 0.0325)
        def side(u, v, sx=sx):
            y = -Y + 0.12 + (L - 0.24) * u; zz = 0.14 + (Hh - 0.24) * v
            d = sum(dp * max(0, 1 - math.hypot(y - a, zz - b_) / r) for (a, b_, r, dp) in dn)
            return Vector((sx * (X - 0.012 - corr(y + 10) - d), y, zz))
        g.grid(side, n, 14)
    n = int((W - 0.24) / 0.0325)
    g.grid(lambda u, v: Vector((-X + 0.12 + (W - 0.24) * u, -Y + 0.012 + corr(u * W), 0.14 + (Hh - 0.24) * v)), n, 4)
    g.grid(lambda u, v: Vector((-X + 0.08 + (W - 0.16) * u, -Y + 0.06 + (L - 0.12) * v, Hh - 0.03 + corr((v * L) + 5) * 0.6 - 0.05 * math.sin(PI * u) * math.sin(PI * v))), 10, int(L / 0.0325))
    g.use(MAT["wood_dk"]).box(0, 0, 0.15, W - 0.1, L - 0.1, 0.03)
    g.flush()
    for k, a in enumerate(doors):
        s = -1 if k == 0 else 1
        dw = X - 0.1
        d = anchor(name + "_door", s * (X - 0.06), Y + 0.01, 0.0, rz=-s * (a or 0.0), parent=e)
        g = Geo("con_door", mat, bevel=0.006, seg=1, parent=d)
        for (px, pz, sx_, sz_) in ((-s * dw / 2, 0.17, dw, 0.08), (-s * dw / 2, Hh - 0.15, dw, 0.08), (-s * 0.03, Hh / 2, 0.06, Hh - 0.24), (-s * (dw - 0.03), Hh / 2, 0.06, Hh - 0.24)):
            g.box(px, 0, pz, sx_, 0.05, sz_)
        g.flush()
        g = Geo("con_door_skin", mat, sharp=25, parent=d)
        g.grid(lambda u, v, s=s: Vector((-s * (0.05 + (dw - 0.1) * u), 0.02 - corr(v * (Hh - 0.3)) * 0.8, 0.17 + (Hh - 0.34) * v)), 6, int(Hh / 0.0325))
        g.use(MAT["steel"])
        for q in (0.32, 0.68):
            g.cyl((-s * dw * q, 0.045, 0.1), (-s * dw * q, 0.045, Hh - 0.08), 0.014, n=8)
            g.box(-s * dw * q, 0.06, 1.05, 0.05, 0.02, 0.2); g.box(-s * dw * (q - 0.09), 0.065, 1.0, 0.2, 0.014, 0.03)
            for zz in (0.35, Hh - 0.35):
                g.box(-s * dw * q, 0.04, zz, 0.07, 0.03, 0.06)
        g.flush()
    return e


def silahhane(H):
    c = LAY["silahhane"]; x0, x1, y0, y1 = c["x0"], c["x1"], c["y0"], c["y1"]
    xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
    e = container(xc, yc, x1 - x0, y1 - y0, c["h"], MAT["blue"], doors=(2.05, 1.75), z=0.05, seed=4, name="silah", rz=-0.02)
    # içi: tüfek rafı (iki yan), cephane, lamba, masa
    rs = random.Random(4)
    g = Geo("rack", MAT["wood"], bevel=0.006, parent=e)
    X, Y = (x1 - x0) / 2, (y1 - y0) / 2
    for z in (0.35, 1.05):
        g.box(-X + 0.2, 0.05, z, 0.16, 2.3, 0.05)
    g.box(-X + 0.13, 0.05, 0.75, 0.03, 2.3, 1.0)
    g.box(0.2, -Y + 0.35, 0.95, 1.4, 0.45, 0.05); g.box(-0.4, -Y + 0.35, 0.55, 0.06, 0.4, 0.8); g.box(0.8, -Y + 0.35, 0.55, 0.06, 0.4, 0.8)
    g.flush()
    for k in range(9):       # dik duran tüfekler: namlu yukarı, rafa yaslı
        yy = -0.95 + k * 0.24
        o = model("bolt_action_rifle_7_62", -X + 0.3, yy, 0.2 + 0.62, 0.0, 0.98, parent=e)
        if o:
            o.rotation_euler = (0, -PI / 2 + 0.12, 0.0)
    for (px, py, pz, a) in ((0.72, 0.65, 0.17, 1.5), (0.72, 0.65, 0.46 + 0.17, 1.45), (0.75, 0.0, 0.17, 1.6), (0.3, -0.6, 0.17, 0.1)):
        model("wooden_military_crate", px, py, pz, a, 0.85, parent=e)
    for (px, py, pz, a) in ((0.55, 0.0, 0.57, 0.3), (0.85, 0.12, 0.57, 0.1), (0.72, 0.6, 1.02, 0.7), (0.1, -1.1, 0.98, 0.3), (0.35, -1.1, 0.98, 0.2)):
        model("ammo_box", px, py, pz, a, 1.0, parent=e)
    hang_lamp(xc + 0.1, yc + 0.5, 2.0, 0.45, 42)
    # çatıda: kum torbaları, branda, uzun anten
    sandbag_wall([(x0 + 0.15, y1 - 0.3), (x1 - 0.15, y1 - 0.3)], 2, 21, z=c["h"] + 0.05)
    g = Geo("s_tarp", MAT["canvas"], sharp=60)
    drape(g, [(x0 - 0.12, y1 - 0.55, c["h"] + 0.09), (x1 - 0.5, y1 - 0.62, c["h"] + 0.1), (x1 - 0.35, y0 + 0.2, c["h"] + 0.09), (x0 - 0.12, y0 + 0.1, c["h"] + 0.09)], 0.0, 0.02, 26, 26, 12)
    g.grid(lambda u, v: Vector((x0 - 0.12 - 0.02 * v, y0 + 0.1 + (y1 - y0 - 0.65) * u, c["h"] + 0.09 - 0.55 * v - 0.12 * v * math.sin(u * 8))), 20, 6)
    g.flush(solid=0.006)
    # önünde L kum torbası siper, cephane kutuları, tabela
    sandbag_wall([(x1 + 0.35, y1 - 1.3), (x1 + 0.4, y1 + 0.55)], 5, 33)
    model("old_military_crate", x0 - 0.75, y1 - 0.4, 0.0, 1.35, 0.95, part="_a$"); model("ammo_box", x0 - 0.75, y1 - 0.45, 0.3, 0.4)
    model("Barrel_02", x0 - 0.5, y0 + 0.9, 0.0, 0.4, 0.95)
    g = Geo("s_sign", MAT["wood_dk"], bevel=0.008)
    sx, sy = x1 + 0.95, y1 + 0.35
    g.beam((sx, sy, -0.1), (sx + 0.03, sy, 1.25), 0.07, 0.05); g.use(MAT["plank"])
    for k in range(3):
        g.box(sx, sy + 0.04, 0.82 + k * 0.16, 1.15, 0.025, 0.15, Matrix.Rotation(0.03 - 0.02 * k, 3, "Y"))
    g.flush()
    text("CEPHANE", (sx, sy + 0.06, 1.0), (1, 0, 0), (0, 0, 1), 0.2, MAT["paint_r"], "Oswald-Bold.ttf", 0.3, 5); text("ATEŞ YASAK", (sx, sy + 0.06, 0.82), (1, 0, 0), (0, 0, 1), 0.11, MAT["paint_b"], "Oswald-Bold.ttf", 0.3, 6)


# ------------------------------------------------------------------ depo: yük vagonu + branda altı raflar
def depo(H):
    c = LAY["depo"]; xc = (c["x0"] + c["x1"]) / 2; L = c["x1"] - c["x0"]
    e = anchor("depo", xc, c["y"], 0.21)
    inf = stock.freight(MAT, L, parent=e, seed=5, opening=1.8, door_shift=1.55)
    stock.roof(MAT, L, inf["W"], inf["zt"], inf["rise"], MAT["corr_b"], parent=e, seed=7, seams=0.75, vents=0, holes=[(-1.4, 0.2, 0.7, 0.08)])
    text("TCDD", (-1.85, inf["f"] + 0.075, 2.3), (1, 0, 0), (0, 0, 1), 0.34, MAT["paint_w"], "Oswald-Bold.ttf", 0.0, 1, parent=e); text("DEPO", (1.62, inf["f"] + 0.135, 2.0), (1, 0, 0), (0, 0, 1), 0.36, MAT["paint_w"], "Oswald-Bold.ttf", 0.3, 2, parent=e)
    text("G 1174  12,5 t", (-1.8, inf["f"] + 0.075, 1.62), (1, 0, 0), (0, 0, 1), 0.13, MAT["paint_w"], "Oswald-Medium.ttf", 0.0, 1, parent=e)
    g = Geo("d_dark", MAT["dark"], parent=e); g.box(0, -0.9, 2.05, L - 0.2, 0.05, 1.9); g.flush()
    rs = random.Random(17)
    z0 = inf["z0"] + 0.03
    g = Geo("d_in", MAT["wood"], bevel=0.006, parent=e)
    crate(g, -0.45, 0.55, z0, 0.62, 0.5, 0.5, 0.1, rs); crate(g, -0.35, 0.45, z0 + 0.53, 0.5, 0.42, 0.4, -0.15, rs); crate(g, 0.45, 0.15, z0, 0.7, 0.55, 0.55, 0.05, rs); g.flush()
    for (px, py, pz) in ((0.35, 0.75, z0), (0.62, 0.82, z0), (0.45, 0.1, z0 + 0.58)):
        model("metal_jerrycan_green", px, py, pz, rs.uniform(-0.3, 0.3), 0.95, parent=e)
    lamp(xc, c["y"] + 0.6, 2.95, power=45)
    # rampa: kalaslar
    f = c["y"] + inf["f"]
    g = Geo("d_ramp", MAT["plank"], bevel=0.008)
    for k in range(4):
        x = xc - 0.55 + k * 0.29; g.beam((x, f + 0.02, 1.24), (x + rs.gauss(0, 0.02), f + 1.75, 0.03), 0.26, 0.045)
    g.use(MAT["wood_dk"])
    for k in range(4):
        t = 0.2 + k * 0.2; g.beam((xc - 0.65, f + 1.75 * t, 1.29 - 1.21 * t), (xc + 0.45, f + 1.75 * t, 1.29 - 1.21 * t), 0.05, 0.03)
    g.flush()
    # sağda branda sundurma: raf, sandık, varil
    tx0, tx1 = c["x0"] - 2.55, c["x0"] - 0.35
    g = Geo("d_tarp", MAT["tarp_blue"], sharp=60)
    drape(g, [(tx0, f + 0.35, 2.0), (tx1, f + 0.4, 2.1), (tx1 + 0.1, f - 1.7, 2.75), (tx0 + 0.1, f - 1.75, 2.55)], 0.16, 0.02, 26, 20, 8); g.flush(solid=0.006)
    g = Geo("d_poles", MAT["wood_dk"], bevel=0.008)
    for (px, py, pz) in ((tx0, f + 0.35, 2.02), (tx1, f + 0.4, 2.12), (tx1 + 0.1, f - 1.7, 2.77), (tx0 + 0.1, f - 1.75, 2.57)):
        g.beam((px, py, -0.1), (px, py, pz), 0.07, 0.07)
    g.flush()
    model("steel_frame_shelves_01", tx0 + 0.75, f - 1.35, 0.0, 0.0, 0.092)
    for (zz, items) in ((0.08, ["metal_jerrycan", "plastic_crate_03", "plastic_jerrycan"]), (0.5, ["cardboard_box_01", "metal_toolbox"]), (0.95, ["russian_food_cans_01", "plastic_crate_02", "oil_tin"]), (1.38, ["cardboard_box_01", "wooden_bucket_01"])):
        for k, n in enumerate(items):
            model(n, tx0 + 0.42 + k * 0.33, f - 1.33, zz * 0.98, rs.uniform(-0.3, 0.3), 0.72)
    g = Geo("d_crates", MAT["wood"], bevel=0.006); pallet(g.use(MAT["wood_dk"]), tx1 - 0.35, f - 0.45, 0.0, 0.08)
    crate(g.use(MAT["wood"]), tx1 - 0.6, f - 0.5, 0.12, 0.6, 0.6, 0.5, 0.1, rs); crate(g.use(MAT["wood_new"]), tx1 - 0.02, f - 0.42, 0.12, 0.5, 0.55, 0.42, -0.1, rs); crate(g, tx1 - 0.5, f - 0.5, 0.65, 0.5, 0.5, 0.4, 0.35, rs); g.flush()
    model("cement_bag", tx0 + 0.5, f - 0.25, 0.0, 0.2); model("cement_bag", tx0 + 0.53, f - 0.27, 0.17, 0.35); model("cement_bag", tx0 + 0.48, f - 0.22, 0.34, 0.1)
    model("hand_truck", tx1 + 0.25, f + 0.25, 0.0, 0.7, 0.95)
    # sağ uçta variller, tüpler, boru istifi
    for (px, py, m_) in ((c["x1"] + 0.55, f - 0.75, "rust"), (c["x1"] + 1.15, f - 0.5, "blue"), (c["x1"] + 0.75, f - 0.15, "redp"), (c["x1"] + 1.35, f - 1.1, "green")):
        barrel(px, py, 0.02, m_)
    barrel(c["x1"] + 1.6, f + 0.25, 0.02, "yellow", tipped=0.5)
    g = Geo("pipes", MAT["rust"], coll=ground_coll)
    for k in range(9):
        row = 0 if k < 4 else (1 if k < 7 else 2)
        q = k if k < 4 else (k - 4 if k < 7 else k - 7)
        g.cyl((c["x0"] + 3.4, f + 0.35 + (q + row * 0.5) * 0.13, 0.09 + row * 0.11), (c["x0"] + 5.7, f + 0.35 + (q + row * 0.5) * 0.13, 0.09 + row * 0.11), 0.06, n=12)
    g.flush()


# ------------------------------------------------------------------ su deposu, yağmur toplayıcı, mezarlar, çit
def water_tank(H):
    x, y = WATER
    g = Geo("tower", MAT["rust_dk"], bevel=0.008)
    zt = 1.75
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.beam((x + sx * 0.88, y + sy * 0.88, -0.1), (x + sx * 0.7, y + sy * 0.7, zt), 0.1, 0.1)
    for sy in (-1, 1):
        g.beam((x - 0.86, y + sy * 0.84, 0.3), (x + 0.74, y + sy * 0.74, 1.5), 0.05, 0.02); g.beam((x + 0.86, y + sy * 0.84, 0.3), (x - 0.74, y + sy * 0.74, 1.5), 0.05, 0.02)
        g.beam((x + sy * 0.84, y - 0.86, 0.3), (x + sy * 0.74, y + 0.74, 1.5), 0.05, 0.02)
    for k in range(6):
        g.use(MAT["wood_dk"]).box(x, y - 0.95 + k * 0.38, zt + 0.04, 2.1, 0.3, 0.07)
    g.flush()
    g = Geo("tank", MAT["green"], sharp=30)
    r, h = 0.95, 1.5
    g.lathe((x, y, zt + 0.08), (0, 0, 1), [(0, r), (h * 0.33, r), (h * 0.34, r + 0.012), (h * 0.36, r), (h * 0.66, r), (h * 0.67, r + 0.012), (h * 0.69, r), (h, r), (h + 0.01, r + 0.03), (h + 0.05, r + 0.03), (h + 0.05, r - 0.02)], 40, close=False)
    g.lathe((x, y, zt + 0.08 + h - 0.02), (0, 0, 1), [(0.03, r), (0.16, r * 0.5), (0.2, 0.001)], 40, close=False)
    for zz in (0.02, h * 0.33 - 0.04, h * 0.33 + 0.1, h * 0.66 - 0.04, h * 0.66 + 0.1, h - 0.04):
        for k in range(46):
            a = 2 * PI * k / 46; g.rivet((x + math.cos(a) * r, y + math.sin(a) * r, zt + 0.08 + zz), (math.cos(a), math.sin(a), 0), 0.017)
    for a in (0.9, 2.2, 3.6, 5.0):
        for k in range(12):
            g.rivet((x + math.cos(a) * r, y + math.sin(a) * r, zt + 0.12 + k * 0.125), (math.cos(a), math.sin(a), 0), 0.017)
    g.use(MAT["rust_dk"])
    for q in (-0.14, 0.14):
        g.cyl((x - 0.25 + q, y + r + 0.05, 0.1), (x - 0.25 + q, y + r + 0.05, zt + h + 0.35), 0.014, n=6)
    for k in range(10):
        g.cyl((x - 0.39, y + r + 0.05, 0.35 + k * 0.32), (x - 0.11, y + r + 0.05, 0.35 + k * 0.32), 0.011, n=6)
    # çıkış borusu, vana, hortum
    g.tube([(x + 0.35, y + 0.5, zt + 0.02), (x + 0.35, y + 0.5, 1.35), (x + 0.35, y + 0.95, 1.2), (x + 0.35, y + 1.15, 1.0)], 0.05, 10)
    g.use(MAT["redp"]).lathe((x + 0.35, y + 0.75, 1.42), (0, 0, 1), [(0, 0.12), (0.02, 0.12)], 16)
    g.flush()
    g = Geo("hose", MAT["rubber"], sharp=70)
    g.tube([(x + 0.35, y + 1.15, 1.02), (x + 0.36, y + 1.24, 0.6), (x + 0.3, y + 1.4, 0.08)] + [(x - 0.1 + math.cos(k * 0.55) * (0.42 - k * 0.006), y + 1.65 + math.sin(k * 0.55) * (0.36 - k * 0.005), 0.05 + 0.007 * k) for k in range(26)], 0.03, 8)
    g.flush()
    text("SU", (x + 0.32, y + r + 0.012, zt + 0.85), (1, -0.33, 0), (0, 0, 1), 0.46, MAT["paint_w"], "Oswald-Bold.ttf", 0.2, 3)
    # yağmur toplayıcı: branda huni + varil
    bx, by = x + 2.1, y + 0.4
    barrel(bx, by, 0.0, "blue", lid=False)
    g = Geo("rain_funnel", MAT["tarp_blue"], sharp=70)
    g.grid(lambda u, v: Vector((bx - 0.9 + 1.8 * u, by - 0.8 + 1.6 * v, 0.98 + 0.75 * max(abs(u - 0.5), abs(v - 0.5)) * 2 - 0.12 * math.sin(PI * u * 2) ** 2 + 0.02 * math.sin(u * 20 + v * 13))), 20, 20)
    g.flush(solid=0.005)
    g = Geo("rain_poles", MAT["wood_dk"], bevel=0.006)
    for (sx, sy) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        g.beam((bx + sx * 0.92, by + sy * 0.82, -0.1), (bx + sx * 0.9, by + sy * 0.8, 1.8), 0.05, 0.05)
    g.flush()
    model("plastic_jerrycan", x - 1.35, y + 1.15, 0.0, 0.3, 1.1); model("wooden_bucket_01", x - 1.0, y + 1.4, 0.0, 0.3); model("metal_jerrycan", x - 1.62, y + 0.95, 0.0, 1.2)


def graves(H):
    rs = random.Random(41)
    for k, (x, y, a) in enumerate(((-5.9, 12.3, 0.05), (-4.75, 12.45, -0.06), (-3.55, 12.55, 0.03), (-2.3, 12.85, 0.1))):
        fresh = k >= 2
        mound(x, y + 0.1, 0.95, 0.24 if fresh else 0.16, MAT["grave"], 60 + k, squash=(0.44, 0.95), rough=0.22, n=0)
        z = H(x, y - 0.95)
        g = Geo("cross", MAT["wood"] if not fresh else MAT["wood_new"], bevel=0.008)
        ln = rs.uniform(-0.1, 0.1)
        g.T = Matrix.Translation((x, y - 0.98, z)) @ Euler((rs.uniform(-0.08, 0.05), ln, a)).to_matrix().to_4x4()
        if k in (0, 2):
            g.box(0, 0, 0.55, 0.1, 0.04, 1.3); g.box(0, 0.025, 0.84, 0.66, 0.035, 0.1, Matrix.Rotation(rs.uniform(-0.05, 0.05), 3, "Y"))
        else:        # tahta mezar tahtası (yuvarlak başlı)
            g.poly([(-0.17, 0, -0.1), (0.17, 0, -0.1), (0.17, 0, 0.68), (0.1, 0, 0.8), (0, 0, 0.84), (-0.1, 0, 0.8), (-0.17, 0, 0.68)], (0, 0.035, 0))
        g.flush()
        nm = ["ALİ", "HASAN", "ZEYNEP", "?"][k]
        text(nm, (x, y - 0.98 + 0.05, z + (0.84 if k in (0, 2) else 0.55)), (1, 0, 0), (0, 0, 1), 0.1, MAT["paint_b"] if k in (2, 1) else MAT["paint_w"], "Oswald-Bold.ttf", 0.4, k)
        g = Geo("grave_stones", MAT["pebble"], sharp=20, coll=ground_coll)
        for j in range(14):
            t = 2 * PI * j / 14; vs, fs = _rock(rs); s = rs.uniform(0.1, 0.17); c = Vector((x + math.cos(t) * 0.5, y + 0.1 + math.sin(t) * 1.0, H(x, y) + 0.03))
            R = Euler((0, 0, rs.uniform(0, 6))).to_matrix(); g.add([tuple(c + R @ (Vector(v) * s)) for v in vs], fs)
        g.flush()
    model("rusted_spade_01", -1.55, 12.5, 0.25, 0.4, 1.05, tilt=(-0.18, 0.1))
    model("rubber_boots", -4.75, 13.3, 0.06, 0.4, 0.55, tilt=(0, 0))
    g = Geo("wreath", MAT["wood_new"], sharp=60); g.flush()


def fence(H):
    """Sol kenar: hurda çit (sac, palet, kapı, tel); hat geçidinde açıklık."""
    rs = random.Random(23)
    pts = [(-17.2, -12.0), (-17.6, -8.5), (-17.4, -5.2), (-17.9, -2.4), (-18.2, 0.6)]
    pts2 = [(-18.6, 8.3), (-18.4, 11.0), (-17.4, 14.0)]
    for P_ in (pts, pts2):
        for a, b_ in zip(P_[:-1], P_[1:]):
            L = math.hypot(b_[0] - a[0], b_[1] - a[1]); d = Vector((b_[0] - a[0], b_[1] - a[1], 0)) / L
            q = 0.0
            g = Geo("fence_post", MAT["wood_dk"], bevel=0.01); g.beam((a[0], a[1], -0.2), (a[0] + rs.gauss(0, 0.05), a[1], 2.4), 0.11, 0.11); g.flush()
            while q < L:
                w = rs.uniform(0.75, 1.15); h = rs.uniform(1.5, 2.25)
                p = Vector((a[0], a[1], H(a[0], a[1]) - 0.05)) + d * q
                kd = rs.random()
                if kd < 0.7:
                    g = Geo("fence_sheet", MAT[rs.choice(["corr_a", "corr_b", "corr_c", "corr_b"])], sharp=60)
                    corr_sheet(g, p + Vector((rs.gauss(0, 0.04), 0, 0)), d + Vector((0, 0, rs.gauss(0, 0.03))), (rs.gauss(0, 0.05), 0, 1), w + 0.1, h, rs=rs, torn=rs.uniform(0, 0.3)); g.flush(solid=0.003)
                else:
                    g = Geo("fence_plank", MAT[rs.choice(["plank", "wood_green", "wood"])], bevel=0.005, seg=1)
                    for k in range(int(w / 0.16)):
                        c = p + d * (0.08 + k * 0.16); g.box(c.x, c.y, h / 2, 0.03, 0.145, h * rs.uniform(0.85, 1.05), rot_z(math.atan2(d.y, d.x) - PI / 2))
                    g.flush()
                q += w
    sandbag_wall([(-17.3, 0.7), (-16.2, 0.9)], 5, 71); sandbag_wall([(-17.6, 7.7), (-16.4, 7.5)], 5, 72)
    g = Geo("razor", MAT["steel"], sharp=80)      # dikenli tel makarası
    for P_ in (pts, pts2):
        for a, b_ in zip(P_[:-1], P_[1:]):
            n = 90
            g.tube([Vector((a[0], a[1], 2.35)).lerp(Vector((b_[0], b_[1], 2.35)), k / n) + Vector((0.17 * math.cos(k * 0.9), 0, 0.17 * math.sin(k * 0.9))) for k in range(n + 1)], 0.0055, 4)
    g.flush()


# ------------------------------------------------------------------ gar arka cephesi, peron, çökmüş sundurma
def station(H):
    rs = random.Random(19)
    X0, X1 = -6.2, 27.0
    zb, zt = -0.2, 9.0
    # duvar: kemerli boşluklar + bomba delikleri boolean ile oyulur; kesit tuğla
    g = Geo("wall", MAT["stone"], sharp=30); g.box((X0 + X1) / 2, WALL_Y - 0.35, (zb + zt) / 2, X1 - X0, 0.7, zt - zb); w = g.flush()
    cut = Geo("cut", MAT["brickcore"], sharp=20)
    bays = [X0 + 2.0 + i * 3.1 for i in range(11)]
    for i, bx in enumerate(bays):
        for (z0, hw, hs) in ((PLAT_Z, 0.78, 2.3), (PLAT_Z + 4.3, 0.62, 2.0)):
            n = 12
            pts = [(bx - hw, WALL_Y + 0.5, z0), (bx + hw, WALL_Y + 0.5, z0)] + [(bx + hw * math.cos(PI * k / n), WALL_Y + 0.5, z0 + hs + hw * math.sin(PI * k / n)) for k in range(n + 1)]
            cut.poly(pts, (0, -1.6, 0))
    c1 = cut.flush()
    md = w.modifiers.new("b", "BOOLEAN"); md.use_self = True; md.object = c1; md.operation = "DIFFERENCE"; md.solver = "EXACT"; c1.hide_render = True; c1.hide_viewport = True
    # yıkık üst kenar ve delikler
    hol = Geo("holes", MAT["brickcore"], sharp=20)
    def blob(x, z, rx, rz):
        n, m_ = 18, 10
        ph = [rs.uniform(0, 6) for _ in range(4)]
        vs = []
        for j in range(m_ + 1):
            y = WALL_Y + 0.6 - 1.9 * j / m_
            for i in range(n):
                a = 2 * PI * i / n
                r = 1 + 0.2 * math.sin(3 * a + ph[0] + j * 0.5) + 0.16 * math.sin(7 * a + ph[1] + j) + 0.08 * math.sin(13 * a + ph[2])
                vs.append((x + math.cos(a) * rx * r, y, z + math.sin(a) * rz * r))
        fs = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(m_) for i in range(n)]
        fs += [tuple(range(n)), tuple(m_ * n + i for i in reversed(range(n)))]
        hol.add(vs, fs)
    for (x, z, rx, rz) in ((-6.4, 5.2, 2.2, 4.4), (-2.2, 8.4, 3.0, 2.9), (3.6, 9.2, 2.4, 2.2), (9.4, 4.7, 0.9, 1.0), (14.1, 3.6, 0.55, 0.65), (12.2, 9.4, 2.8, 2.2), (18.8, 5.6, 1.7, 2.1), (6.2, 2.9, 0.42, 0.36), (23.5, 8, 3.5, 3.5)):
        blob(x, z, rx, rz)
    c2 = hol.flush()
    md = w.modifiers.new("b2", "BOOLEAN"); md.use_self = True; md.object = c2; md.operation = "DIFFERENCE"; md.solver = "EXACT"; c2.hide_render = True; c2.hide_viewport = True
    # bombe silme taşları: kaide, kat silmesi, kemer taşları
    g = Geo("trim", MAT["stone"], bevel=0.02)
    for x in np.arange(X0 + 2.6, X1, 0.92):
        if rs.random() < 0.9:
            g.box(x, WALL_Y + 0.05, PLAT_Z + 0.3, 0.9, 0.12, 0.6)
        if rs.random() < 0.8 and x > 0:
            g.box(x, WALL_Y + 0.09, PLAT_Z + 3.75, 0.9, 0.2, 0.17); g.box(x, WALL_Y + 0.05, PLAT_Z + 3.6, 0.9, 0.12, 0.13)
    for bx in bays[1:]:
        for k in range(11):
            a = PI * (k + 0.5) / 11
            if rs.random() < 0.92:
                R = Matrix.Rotation(-(a - PI / 2), 3, "Y")
                g.box(bx + math.cos(a) * 0.93, WALL_Y + 0.05, PLAT_Z + 2.3 + math.sin(a) * 0.93, 0.255, 0.12, 0.32 if k != 5 else 0.42, R)
        for s in (-1, 1):
            for k in range(5):
                if rs.random() < 0.88:
                    g.box(bx + s * 0.92, WALL_Y + 0.045, PLAT_Z + 0.24 + k * 0.45, 0.3 if k % 2 else 0.22, 0.1, 0.42)
    g.flush()
    # boşluklarda: kırık doğrama, tahta kapama, iç karanlık
    d = Geo("st_dark", MAT["dark"]); d.box((X0 + X1) / 2, WALL_Y - 2.2, 4, X1 - X0, 0.1, 9); d.flush()
    g = Geo("st_frames", MAT["wood_green"], bevel=0.008)
    for i, bx in enumerate(bays):
        for (z0, hw, hs) in ((PLAT_Z, 0.78, 2.3), (PLAT_Z + 4.3, 0.62, 2.0)):
            y = WALL_Y - 0.3
            r = rs.random()
            if r < 0.75:
                g.use(MAT["wood_green"])
                for s in (-1, 1):
                    g.box(bx + s * (hw - 0.04), y, z0 + hs / 2, 0.08, 0.08, hs)
                g.box(bx, y, z0 + hs, hw * 2, 0.08, 0.08)
                if rs.random() < 0.6:
                    g.box(bx, y, z0 + hs / 2, 0.06, 0.07, hs, Matrix.Rotation(rs.choice((0, 0, 0.2)), 3, "Y"))
                for k in range(5):
                    a = PI * (k + 1) / 6
                    if rs.random() < 0.7:
                        g.beam((bx, y, z0 + hs), (bx + math.cos(a) * hw, y, z0 + hs + math.sin(a) * hw), 0.04, 0.04)
            if z0 < 1.5 and rs.random() < 0.65:
                g.use(MAT["plank"])
                for k in range(rs.randint(4, 7)):
                    g.box(bx + rs.gauss(0, 0.05), WALL_Y - 0.1 + rs.uniform(-0.02, 0.05), z0 + 0.25 + k * 0.33 + rs.gauss(0, 0.04), 1.75, 0.03, rs.uniform(0.14, 0.24), Matrix.Rotation(rs.gauss(0, 0.1), 3, "Y"))
    g.flush()
    # kurum: yanmış boşlukların üstünde
    for bx in (bays[3], bays[4], bays[6], bays[8]):
        for (z0, h, w_) in ((PLAT_Z + 2.2, 2.2, 2.3),):
            vs = [P(bx - w_ / 2, WALL_Y + 0.012, z0), P(bx + w_ / 2, WALL_Y + 0.012, z0), P(bx + w_ / 2, WALL_Y + 0.012, z0 + h), P(bx - w_ / 2, WALL_Y + 0.012, z0 + h)]
            ruins.soot_quad(vs, MAT["soot"])
    text("HAYDARPAŞA", (bays[5] + 1.5, WALL_Y + 0.03, PLAT_Z + 3.32), (1, 0, 0), (0, 0, 1), 0.42, MAT["paint_b"], "Oswald-Bold.ttf", 0.0, 2)
    # peron: kırık kenar taşlı döşeme
    g = Geo("platform", MAT["concrete"], bevel=0.025, coll=ground_coll)
    x = -3.0
    while x < X1:
        w_ = 1.55
        broken = (-1.0 < x < 0.6) or (3.4 < x < 4.6) or rs.random() < 0.05
        if not broken:
            g.box(x + w_ / 2, (WALL_Y + PLAT_Y) / 2 - 0.1, PLAT_Z / 2 - 0.1 + rs.gauss(0, 0.012), w_ - 0.015, PLAT_Y - WALL_Y - 0.25, PLAT_Z + 0.2, Euler((rs.gauss(0, 0.008), rs.gauss(0, 0.008), 0)).to_matrix())
            g.box(x + w_ / 2, PLAT_Y - 0.12 + rs.gauss(0, 0.02), PLAT_Z - 0.06 + rs.gauss(0, 0.012), w_ - 0.02, 0.4, 0.2, Euler((rs.gauss(0, 0.02), rs.gauss(0, 0.012), rs.gauss(0, 0.01))).to_matrix())
        else:
            for k in range(2):
                g.box(x + rs.uniform(0.3, 1.2), rs.uniform(WALL_Y + 0.5, PLAT_Y - 0.1), rs.uniform(0.1, 0.35), rs.uniform(0.7, 1.3), rs.uniform(0.5, 1.0), 0.22, Euler((rs.uniform(-0.5, 0.5), rs.uniform(-0.5, 0.5), rs.uniform(0, 3))).to_matrix())
        x += w_
    g.flush()
    # çökmüş sundurma: ayakta kalan iki döküm sütun + yatık makaslar + sarkan saclar
    g = Geo("canopy", MAT["rust_dk"], bevel=0.008)
    for cx in (2.3, 12.4, 16.8):
        zt_ = 3.9 if cx > 5 else 3.0
        g.cyl((cx, PLAT_Y - 0.75, PLAT_Z - 0.05), (cx, PLAT_Y - 0.75, PLAT_Z + 0.35), 0.15, 0.12, 12); g.cyl((cx, PLAT_Y - 0.75, PLAT_Z + 0.35), (cx + rs.gauss(0, 0.03), PLAT_Y - 0.75, zt_), 0.075, 0.06, 12)
        g.lathe((cx, PLAT_Y - 0.75, zt_ - 0.12), (0, 0, 1), [(0, 0.08), (0.05, 0.13), (0.12, 0.14)], 14)
    def truss(a, b_, h, up=(0, 0, 1), n=7):
        a, b_, up = Vector(a), Vector(b_), Vector(up).normalized()
        g.beam(a, b_, 0.07, 0.07); g.beam(a + up * h, b_ + up * h, 0.07, 0.07)
        for k in range(n + 1):
            p = a.lerp(b_, k / n); g.beam(p, p + up * h, 0.035, 0.035)
            if k < n:
                g.beam(p, a.lerp(b_, (k + 1) / n) + up * h, 0.03, 0.03)
        g.rivets(a + Vector((0, 0.04, 0)), b_ + Vector((0, 0.04, 0)), 0.18, (0, 1, 0), 0.016)
    truss((2.4, -12.2, 2.95), (4.9, -9.9 - 1.0, 0.35), 0.42, (0.25, 0.1, 1)); truss((1.0, -12.9, 0.95), (4.0, -11.2, 0.55), 0.4, (-0.2, 0.75, 0.5))
    truss((12.4, PLAT_Y - 0.75, 3.75), (16.8, PLAT_Y - 0.75, 3.85), 0.42, n=9); truss((12.5, PLAT_Y - 0.7, 3.9), (10.2, WALL_Y + 0.15, 4.15), 0.35, n=4)
    g.flush()
    for (org, ux, uy, w_, h_, m_, bd) in (((2.6, -12.7, 1.75), (1, 0.35, -0.55), (-0.2, 1, -0.4), 1.6, 1.9, "corr_b", 0.2), ((12.6, -13.0, 4.3), (1, 0, 0.02), (0, 1, -0.12), 1.4, 2.3, "corr_b", -0.5),
                                          ((14.9, -13.0, 4.33), (1, 0, 0.02), (0, 1, -0.12), 1.2, 2.0, "corr_a", -0.2), ((0.3, -11.9, 1.05), (1, 0.2, 0.1), (0.1, 1, -0.55), 1.3, 1.7, "corr_a", 0.1)):
        s = Geo("canopy_sheet", MAT[m_], sharp=60); corr_sheet(s, org, ux, uy, w_, h_, bend=bd, rs=rs, torn=0.4); s.flush(solid=0.003)


def wreck_coach(H):
    """Arka hatta yanmış yolcu vagonu iskeleti."""
    e = anchor("burnt", -12.6, T2, 0.2, rx=0.05)
    M2 = dict(MAT); L = 7.2; W = 2.7
    stock.underframe(M2, L, parent=e)
    rs = random.Random(9)
    g = Geo("burnt", MAT["rust_dk"], bevel=0.008, parent=e)
    z0, zt = 1.02, 3.0
    for s in (-1, 1):
        n = 9
        for i in range(n + 1):
            x = -L / 2 + L * i / n
            h = zt if rs.random() < 0.8 else rs.uniform(1.6, 2.6)
            g.beam((x, s * W / 2, z0), (x + rs.gauss(0, 0.05), s * W / 2 + rs.gauss(0, 0.04), h), 0.06, 0.06, up=(1, 0, 0))
        g.beam((-L / 2, s * W / 2, zt), (L / 2 * rs.uniform(0.5, 1), s * (W / 2 - 0.05), zt - 0.1), 0.06, 0.07); g.beam((-L / 2, s * W / 2, 1.85), (L / 2, s * W / 2, 1.82), 0.05, 0.08)
    for i in range(8):
        x = -L / 2 + L * i / 7
        if rs.random() < 0.8:
            pts = [(x + rs.gauss(0, 0.03), W / 2 * math.cos(PI * k / 10), zt + 0.42 * math.sin(PI * k / 10) - (0.3 if i == 4 else 0) * math.sin(PI * k / 10)) for k in range(11)]
            for a, b_ in zip(pts[:-1], pts[1:]):
                g.beam(a, b_, 0.05, 0.05)
    g.use(MAT["dark"]).box(0, 0, z0, L, W, 0.06)
    g.flush()
    g = Geo("burnt_skin", MAT["rust"], sharp=50, parent=e)
    for (u, w_, za, zb, s) in ((-3.6, 1.7, 1.02, 1.85, 1), (-1.0, 2.0, 1.02, 1.82, 1), (1.9, 1.7, 1.02, 1.8, 1), (-3.6, 0.8, 1.85, 3.0, 1), (0.2, 0.7, 1.85, 2.9, 1)):
        g.grid(lambda a, b_, u=u, w_=w_, za=za, zb=zb, s=s: Vector((u + w_ * a, s * (W / 2 + 0.035 + 0.05 * math.sin(a * 5 + u) * b_), za + (zb - za) * b_)), 14, 8)
    g.flush(solid=0.008)
    for k in range(5):
        c = Geo("burnt_roof", MAT["corr_b"], sharp=60, parent=e)
        corr_sheet(c, (-3.4 + k * 1.1, -1.1 + 0.2 * (k % 2), 3.35 + rs.gauss(0, 0.05)), (1, 0, rs.gauss(0, 0.06)), (0, 1, 0.0), 0.95, rs.uniform(0.9, 1.8), rs=rs, torn=0.6, bend=-0.2)
        c.flush(solid=0.003)


def poles_cables(H):
    """Kamp aydınlatması: vagon-çadır-sundurma arasında ampullü kablo; kenarda iki ahşap direk."""
    pl = [(-4.4, -6.9, 4.1), (3.1, -5.2, 3.7)]
    g = Geo("cpoles", MAT["wood_dk"], bevel=0.01)
    for (x, y, h) in pl:
        g.cyl((x, y, -0.3), (x + 0.04, y, h), 0.06, 0.045, 9); g.beam((x - 0.3, y, h - 0.15), (x + 0.32, y, h - 0.13), 0.05, 0.05)
    g.flush()
    runs = [((-4.4, -6.9, 4.05), (3.1, -5.2, 3.65), 0.55, 7), ((3.1, -5.2, 3.65), (5.5, -3.7, 3.1), 0.2, 2), ((-4.4, -6.9, 4.05), (-6.6, -4.4, 3.85), 0.15, 0)]
    for (a, b_, sag, n) in runs:
        pts = cable(a, b_, sag, 0.008, MAT["cable"], 24)
        for k in range(n):
            p = pts[int((k + 0.7) * 23 / n) % 24]
            g = Geo("bulbs", MAT["cable"]); g.cyl(p, p - Vector((0, 0, 0.07)), 0.018, n=7); g.use(MAT["bulb"]).ball(p - Vector((0, 0, 0.11)), 0.034, 8, 6); g.flush()
            if k % 2 == 1:
                FXP.append({"kind": "lamp", "p": [p.x, p.y, p.z - 0.11], "s": 0.5}); lamp(p.x, p.y, p.z - 0.2, power=14)
    # projektör ve jeneratör trenin yanında
    model("portable_generator", -4.6, 9.7, 0.0, 0.3, 1.0)


def hoist(H):
    """Üç ayaklı vinç: caraskalda motor bloğu; atölyenin önünde."""
    x, y = 4.35, -4.7
    ap_ = Vector((x, y, 3.0))
    g = Geo("tripod", MAT["rust_dk"], sharp=40)
    for a in (0.7, 2.75, 4.9):
        g.cyl((x + math.cos(a) * 1.05, y + math.sin(a) * 0.95, 0), ap_, 0.035, n=8)
    g.lathe(ap_ - Vector((0, 0, 0.12)), (0, 0, 1), [(0, 0.1), (0.16, 0.1), (0.2, 0.05)], 12)
    g.use(MAT["yellow"]).box(x, y, 2.6, 0.2, 0.14, 0.26); g.use(MAT["iron"])
    g.tube([(x, y, 2.5), (x, y, 1.55)], 0.013, 5); g.tube([(x + 0.07, y, 2.5), (x + 0.08, y, 1.3), (x + 0.1, y, 1.9)], 0.008, 5)
    g.box(x, y, 1.18, 0.62, 0.42, 0.46); g.box(x, y, 1.46, 0.5, 0.2, 0.12)
    for k in range(4):
        g.cyl((x - 0.22 + k * 0.15, y + 0.2, 1.24), (x - 0.22 + k * 0.15, y + 0.3, 1.2), 0.035, n=8)
    g.cyl((x + 0.31, y, 1.1), (x + 0.39, y, 1.1), 0.14, n=16)
    g.flush()


# ------------------------------------------------------------------ moloz, ot, dağınıklık
def dress(H, K):
    rs = random.Random(3110)
    # moloz yığınları (yollara taşmaz)
    for a in ((-0.4, -11.9, 1.5, 0.75, 11, 70, (1.2, 0.8)), (4.0, -12.0, 1.1, 0.55, 12, 45, (1.2, 0.8)), (-4.6, -11.6, 2.0, 1.15, 13, 90, (1.3, 0.8)), (17.6, -10.0, 1.6, 0.8, 14, 60, (1.2, 0.8)),
              (-15.4, -5.6, 1.1, 0.5, 15, 40, (1.0, 1.0)), (15.6, -5.4, 1.2, 0.5, 16, 40, (1.1, 0.8)), (18.4, 9.4, 1.6, 0.6, 17, 50, (1.2, 0.8)), (-15.8, 12.0, 1.5, 0.6, 18, 45, (1.1, 0.9)),
              (0.8, 14.8, 1.7, 0.5, 19, 50, (1.4, 0.7)), (8.8, 13.6, 1.5, 0.45, 20, 45, (1.4, 0.7))):
        K.rubble_pile(a[0], a[1], a[2], a[3], a[4], n=a[5], squash=a[6], planks=5, rebar=4)
    # kömür yığını, tomruk/kalas istifi, hurda kümeleri
    mound(15.2, -0.4, 1.35, 0.72, MAT["coal"], 5, squash=(1.1, 0.8), rough=0.8, n=170, chunk=lumps(MAT["coal"], 0.1, 0.24))
    model("rusted_spade_01", 14.2, 0.55, 0.35, 0.9, 1.05, tilt=(0.5, 0.2))
    scrap_heap(-14.6, 1.0 - 4.6, 0.8, 0.4, 8); scrap_heap(15.2, -7.2, 0.9, 0.45, 9)
    g = Geo("timber", MAT["plank"], bevel=0.006, seg=1)
    for k in range(18):
        r = k // 6; g.box(9.6 + rs.gauss(0, 0.04), 11.1 + (k % 6) * 0.21, 0.1 + r * 0.06 + H(9.6, 11.4), 2.6 + rs.uniform(-0.2, 0.2), 0.19, 0.045, rs.gauss(0, 0.02))
    g.use(MAT["wood_dk"]).box(8.8, 11.6, 0.04 + H(9.6, 11.4), 0.09, 1.3, 0.08); g.box(10.4, 11.6, 0.04 + H(9.6, 11.4), 0.09, 1.3, 0.08); g.flush()
    # kablo makarası, varil ateşi, jerikan ve sandık öbekleri
    spool(-0.6, 10.9, 0.55, 0.62, 0.35); spool(12.0, 11.4, 0.42, 0.5, 1.2, flat=True)
    barrel(9.3, -1.0 + 0.55 - 0.9 + 11.0 + 0.2, 0.0, "rust_dk", fire=True)
    barrel(-12.4, 1.2, 0.0, "rust", fire=True)
    model("wheelchair_01", 17.0, 7.6, 0.0, 2.0, 0.95, tilt=(0.0, 1.45), sink=0.05)
    for (n, x, y, z, a, s) in (("trashbag", 2.6, -9.6, 0.0, 0.3, 1.1), ("trashbag", 2.95, -9.2, 0.0, 1.3, 0.95), ("cardboard_box_01", -12.4, -6.4, 0.0, 0.3, 1.1),
                               ("old_tyre", 13.9, 10.1, 0.08, 0.2, 1.0), ("barrel_03", -6.6, 10.15, 0.0, 0.3, 0.95), ("sofa_02", -4.4, -0.2 - 4.8, 0.0, 1.2, 0.95),
                               ("old_military_crate", 1.9, 10.9, 0.0, 0.2, 1.0), ("plastic_crate_02", -3.5, 9.5, 0.0, 0.5, 1.0), ("boombox", -3.95, -4.25, 0.02, 1.2, 0.0001)):
        if s > 0.01:
            model(n, x, y, z, a, s, tilt=(PI / 2, 0.0) if n == "old_tyre" else (0, 0), part="_b$" if n == "old_military_crate" else None)
    # örtülü araba (hurda otomobil), kurumuş ağaç
    model("covered_car", 18.6, -6.9, -0.05, 0.5, 1.0)
    model("dead_tree_trunk_02", -13.2, 12.6, 0.1, 0.3, 1.0); model("dead_tree_trunk", 5.2, 13.4, 0.05, 0.1, 1.0)
    dead_tree(-16.0, -8.6, 5.6, 4); dead_tree(20.0, 0.4, 5.0, 9)
    barrel(-6.55, 9.5, 0.0, "rust")
    prints(H)
    # çamurda kalaslar
    g = Geo("mud_planks", MAT["plank"], bevel=0.008, seg=1, coll=ground_coll)
    for (x, y, a, n) in ((1.95, -4.6, 1.75, 3), (-6.9, 0.35, 0.1, 3), (12.9, -0.2, 1.4, 3), (-3.2, 10.2, 0.2, 2), (-8.4, 12.75, 0.05, 3), (0.0, -5.75, 0.05, 2), (7.5, -7.35, 0.02, 2)):
        for k in range(n):
            c, s = math.cos(a), math.sin(a); o = (k - (n - 1) / 2) * 0.27
            g.box(x - s * o + rs.gauss(0, 0.03), y + c * o, H(x, y) * 0.3 + 0.045 + rs.gauss(0, 0.006), rs.uniform(1.7, 2.3), 0.22, 0.04, Euler((rs.gauss(0, 0.03), rs.gauss(0, 0.012), a + rs.gauss(0, 0.05))).to_matrix())
    g.flush()
    # alçak döküntü
    paths = [smooth_path(p) for (p, w, d) in PATHS]
    solid = [(c["x0"] - 0.3, c["x1"] + 0.3, c.get("y0", c.get("y", 0) - 1.5) - 0.3, c.get("y1", c.get("y", 0) + 1.5) + 0.3) for c in LAY.values()]

    def clear(x, y, pad=0.0):
        for (a, b_, c, d) in solid:
            if a - pad < x < b_ + pad and c - pad < y < d + pad:
                return False
        return True

    def pdist(x, y):
        return min(min(math.hypot(x - q[0], y - q[1]) for q in p[::2]) for p in paths)
    g = Geo("debris", MAT["chunk"], sharp=20, coll=ground_coll)
    for k in range(700):
        x, y = rs.uniform(-20, 21), rs.uniform(-12, 17)
        if not in_view(np.float64(x), np.float64(y), 0.5) or not clear(x, y):
            continue
        vs, fs = _rock(rs); s = rs.choice((0.05, 0.06, 0.08, 0.1, 0.14, 0.2)) * (0.7 if pdist(x, y) < 0.8 else 1.0)
        c = Vector((x, y, H(x, y) + s * 0.12)); R = Euler((rs.uniform(0, 6), rs.uniform(0, 6), rs.uniform(0, 6))).to_matrix()
        g.use(MAT[rs.choice(["chunk", "chunk2", "brick", "brick", "stone"])]); g.add([tuple(c + R @ (Vector(v) * s * (1.2 if j % 2 else 0.9))) for j, v in enumerate(vs)], fs)
    g.flush()
    g = Geo("litter", MAT["paper"], sharp=80, coll=ground_coll)
    for k in range(85):
        x, y = rs.uniform(-18, 19), rs.uniform(-11, 15)
        if not clear(x, y):
            continue
        a = rs.uniform(0, 6.3); w, h = rs.uniform(0.06, 0.15), rs.uniform(0.05, 0.11); z = H(x, y) + 0.02; c, s = math.cos(a), math.sin(a)
        g.use(MAT[rs.choice(["paper", "paper", "wood", "rust_dk", "wood_dk", "corr_b"])])
        g.add([(x + c * px - s * py, y + s * px + c * py, z + rs.uniform(0, 0.03)) for (px, py) in ((-w, -h), (w, -h), (w, h), (-w, h))], [(0, 1, 2, 3)])
    g.flush()
    # ---- otlar: yollar ve avlu dışında, ray aralarında, duvar diplerinde
    n = 0
    for k in range(9000):
        x, y = rs.uniform(-21, 23), rs.uniform(-13, 18)
        if not in_view(np.float64(x), np.float64(y), 0.4) or not clear(x, y, 0.0) or (-6.6 < x < -1.7 and 11.1 < y < 13.6 and rs.random() < 0.8):
            continue
        d = pdist(x, y)
        yard = math.hypot((x - 1.0) / 6.5, (y + 3.2) / 2.6) < 1.0 or math.hypot((x - 3.5) / 8.5, (y - 8.4) / 1.8) < 1.0
        near = min(abs(y - T1), abs(y - T2))
        p = 0.6
        if d < 0.75 or yard:
            p = 0.02
        elif d < 1.2:
            p = 0.22
        elif near < 1.9:
            p = 0.13 if abs(y - T1) < 1.9 else 0.5
        cl = _n2(x, y)
        if rs.random() < p * (0.35 + 1.5 * cl):
            K.tuft(x, y, H(x, y) - 0.01, big=rs.uniform(0.95, 1.6) * (0.8 + 0.6 * cl)); n += 1
    for k in range(60):        # çalılar
        x, y = rs.uniform(-20, 22), rs.uniform(-12.5, 17)
        if in_view(np.float64(x), np.float64(y), 0.4) and clear(x, y, 0.2) and pdist(x, y) > 1.5 and min(abs(y - T1), abs(y - T2)) > 2.0 and not (math.hypot((x - 1.0) / 6.8, (y + 3.2) / 3) < 1.1):
            nm = rs.choice(["shrub_02", "shrub_03", "shrub_04"])
            K.gm(nm, x, y, H(x, y), part={"shrub_02": "^shrub_02_%s$" % rs.choice("abcd"), "shrub_03": "^shrub_03_%s$" % rs.choice("abcd")}.get(nm), scale=rs.uniform(0.9, 1.6) * (0.35 if nm == "shrub_02" else 1.0))
    print("ot", n, flush=True)


def _n2(x, y):
    return float(fbm(np.array([x]), np.array([y]), 0.32, 3, 71)[0]) ** 2 * 2.6


def spool(x, y, r, w, a, flat=False):
    g = Geo("spool", MAT["wood_dk"], bevel=0.01)
    if flat:
        g.T = Matrix.Translation((x, y, 0.02))
    else:
        g.T = Matrix.Translation((x, y, r)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(PI / 2, 4, "X") @ Matrix.Translation((0, 0, -w / 2))
    for z in (0, w):
        g.cyl((0, 0, z), (0, 0, z + 0.04), r, n=28)
        for k in range(5):
            q = -r * 0.8 + k * r * 0.4; l = math.sqrt(max(0.01, r * r - q * q)); g.box(q, 0, z + (0.05 if z else -0.012), 0.012, 2 * l * 0.98, 0.012)
    g.use(MAT["cable"]).cyl((0, 0, 0.04), (0, 0, w), r * 0.62, n=24)
    for k in range(9):
        g.lathe((0, 0, 0.06 + k * (w - 0.08) / 9), (0, 0, 1), [(0, r * 0.62), (0.03, r * 0.66), (0.06, r * 0.62)], 24, close=False)
    g.flush()


def dead_tree(x, y, h, seed):
    rs = random.Random(seed)
    g = Geo("dead_tree", MAT["wood_dk"], sharp=70)

    def br(p, d, L, r, lev):
        pts = [Vector(p)]; dd = Vector(d).normalized(); rr = [r]
        n = 6
        for k in range(n):
            dd = (dd + Vector((rs.gauss(0, 0.16), rs.gauss(0, 0.16), rs.gauss(0.04, 0.1)))).normalized()
            pts.append(pts[-1] + dd * L / n); rr.append(r * (1 - 0.62 * (k + 1) / n))
        g.tube(pts, rr, 8 if lev < 2 else 5)
        if lev < 3:
            for k in range(3 if lev == 0 else 3):
                i = rs.randint(2, n); a = rs.uniform(0, 6.3)
                nd = (dd * 0.7 + Vector((math.cos(a), math.sin(a), rs.uniform(0.1, 0.7))) * 0.9)
                br(pts[i], nd, L * rs.uniform(0.45, 0.7), rr[i] * 0.72, lev + 1)
    br((x, y, -0.1), (0.08, 0.1, 1), h * 0.55, 0.17, 0)
    g.flush()


# ------------------------------------------------------------------
def build(parts="all"):
    """Durağan kampı kurar. parts: 'all' ya da virgüllü bölüm adları (hızlı önizleme)."""
    materials(); MAT["rail"] = mat_rail()
    kit_G = {"m": lambda v: v * PX, "MAT": MAT, "OBST": []}
    global KIT
    K = KIT = ruins.Kit(kit_G, 2024); K.xmax = 99.0
    # üsteki moloz ıslak ve isli: Kit'in açık betonu yerine koyu, topraklı karışım
    MAT["mound"] = mat_layered("camp_mound", ("rubble", 1.1, (0.40, 0.36, 0.32)), [
        {"asset": "brown_mud_rocks_01", "size": 1.4, "tint": (0.62, 0.52, 0.43), "scale": 1.6, "lo": 0.42, "hi": 0.62},
        {"asset": "dirt", "size": 1.6, "tint": (0.42, 0.35, 0.29), "scale": 0.9, "lo": 0.52, "hi": 0.68, "cavity": 0.9}], grime=0.6)
    MAT["chunk"] = mat_pbr("camp_chunk", "concrete_debris", 0.7, (0.46, 0.43, 0.39), 0.35)
    MAT["chunk2"] = mat_pbr("camp_chunk2", "hacked_concrete", 0.7, (0.40, 0.37, 0.33), 0.35)
    MAT["pebble"] = mat_pbr("camp_pebble", "hacked_concrete", 0.5, (0.27, 0.245, 0.215), 0.35)
    MAT["brick"] = mat_pbr("camp_brick", "castle_brick_broken_06", 0.9, (0.56, 0.42, 0.35), 0.35)
    K.chunk_mats = [MAT["chunk"], MAT["chunk2"], MAT["pebble"], MAT["brick"], MAT["brick"], MAT["pebble"]]
    H, _ = terrain(0.045 if parts == "all" else 0.09)
    todo = {"tracks": tracks, "kogus": kogus, "fire": campfire, "revir": revir, "atolye": atolye, "silahhane": silahhane, "depo": depo, "water": water_tank,
            "graves": graves, "fence": fence, "station": station, "wreck": wreck_coach, "poles": poles_cables, "hoist": hoist}
    for k, fn in todo.items():
        if parts == "all" or k in parts.split(","):
            fn(H); print("kamp:", k, flush=True)
    if parts == "all" or "dress" in parts:
        dress(H, K); print("kamp: dress", flush=True)
    return H


def spots(H):
    """Kişi durakları (metre): yer -> [{p, face, role, z}]. face: baktığı nokta. role: back.gd'deki işler."""
    k, r, a, s, d = LAY["kogus"], LAY["revir"], LAY["atolye"], LAY["silahhane"], LAY["depo"]
    fx, fy = FIRE; wx, wy = WATER
    S = lambda x, y, tx, ty, role, **kw: dict({"p": [round(x, 2), round(y, 2)], "face": [round(tx, 2), round(ty, 2)], "role": role}, **kw)
    return {
        "ates": [S(fx - 1.32, fy + 0.28, fx, fy, "sit"), S(fx + 0.25, fy - 1.28, fx, fy, "sit"), S(fx - 0.98, fy + 1.45, fx, fy, "sit"), S(fx + 1.3, fy + 1.05, fx, fy, "talk"), S(fx + 1.05, fy - 0.75, fx, fy, "wrench")],
        "kogus": [S(k["x0"] + 2.2, k["y"] + 2.35, k["x0"] + 3.0, k["y"] + 2.45, "talk", pair=1), S(k["x0"] + 3.2, k["y"] + 2.45, k["x0"] + 2.2, k["y"] + 2.35, "talk", pair=0),
                  S(k["x0"] - 1.2, k["y"] + 1.75, k["x0"] - 1.2, k["y"] + 0.5, "talk", tag="çamaşır"), S(k["x1"] - 0.5, k["y"] + 2.45, k["x1"] - 0.95, k["y"] + 1.6, "hammer", tag="odun")],
        "revir": [S((r["x0"] + r["x1"]) / 2 - 0.55, r["y1"] - 0.2, 0.4, 0.0, "sit"), S(r["x1"] - 0.2, r["y1"] + 0.35, r["x1"] - 0.6, r["y1"] - 1, "wrench"), S(r["x0"] + 0.3, r["y1"] + 0.5, r["x0"] + 1.2, r["y1"] + 0.6, "idle"),
                  S(r["x0"] + 1.5, r["y1"] + 0.55, r["x0"] + 0.4, r["y1"] + 0.5, "sit")],
        "atolye": [S(a["x0"] + 1.1, a["y1"] - 0.3, a["x0"] + 1.15, a["y1"] - 0.95, "hammer", tag="örs"), S(a["x0"] + 3.0, a["y0"] + 1.35, a["x0"] + 3.0, a["y0"] + 0.5, "wrench"), S(4.35, -3.75, 4.35, -4.7, "wrench", tag="motor"),
                   S(a["x1"] + 0.4, a["y1"] + 0.75, a["x1"] + 1.05, a["y1"] - 0.3, "weld", tag="hurda")],
        "silahhane": [S((s["x0"] + s["x1"]) / 2 - 0.1, s["y1"] - 0.75, s["x0"], s["y1"] - 1.0, "wrench"), S(s["x0"] + 0.2, s["y1"] + 1.25, s["x1"] + 1.0, s["y1"] + 1.6, "idle", tag="nöbet"), S(s["x1"] - 0.4, s["y1"] + 0.75, s["x1"] - 1.0, s["y1"] - 0.6, "talk")],
        "depo": [S((d["x0"] + d["x1"]) / 2 - 0.1, d["y"] + 3.4, (d["x0"] + d["x1"]) / 2 - 0.1, d["y"], "carry"), S(d["x0"] - 1.2, d["y"] + 2.0, d["x0"] - 1.4, d["y"] + 0.5, "wrench"), S(d["x1"] + 0.2, d["y"] + 2.3, d["x1"] + 0.9, d["y"] + 0.8, "idle")],
        "su": [S(wx + 0.35, wy + 1.75, wx + 0.35, wy + 0.6, "wrench"), S(wx - 1.3, wy + 1.8, wx - 1.2, wy + 0.8, "carry")],
        "mezar": [S(-3.5, 14.1, -3.5, 12.0, "idle"), S(-2.2, 14.3, -2.3, 12.6, "idle")],
        "gezi": [S(-14.6, 2.2, -10, 2.2, "idle"), S(12.5, 0.6, 4, 1.4, "idle"), S(11.0, 8.9, 6, 7.0, "idle"), S(-0.6, 9.4, 4, 7, "talk"), S(-12.6, 2.25, -12.4, 1.2, "idle"), S(2.6, -2.2, -2, -3, "talk"), S(16.6, 9.4, 12, 9, "idle")],
    }
