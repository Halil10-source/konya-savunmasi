"""Enkaz otomobil: 80'lerin köşeli sedanı. Kaporta tek parça kesitten örülür (etek, bel çizgisi, omuz yuvarlağı), kapı
aralıkları ve kolları, çamurluk ağızları, yağmurluk, ızgara, far yuvaları, tampon, kırık cam kenarları, gerçek lastik ve jant.
Yanmış kabukta kül, pas ve is; boyalı kabukta solmuş boya, kenardan yürüyen pas, mermi delikleri."""
import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix
from common import *
import common
from ruinkit import fbm, raw_mesh, raw_box, tube, cyl_obj, put

L_, W_, BELT, ROOF = 4.25, 1.70, 0.90, 1.38
H2 = L_ / 2
WX = (-1.22, 1.30)                     # dingiller
RA = 0.375                             # çamurluk ağzı
CAB = (-1.30, 0.86)                    # kabin (bagaj dibi, ön cam dibi)
RX = (-0.88, 0.22)                     # tavan
DOORS = ((-0.10, 0.80), (-0.93, -0.12))


def _smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _attr(o, name, val):
    o.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.asarray(val, np.float32).reshape(-1))


def grid(name, P, keep, mat, thick=0.0, rust=None):
    """P: (n, k, 3) nokta ızgarası; keep: hücre maskesi. rust: köşe başına ek pas (0..1)."""
    n, k = P.shape[:2]
    id_ = np.arange(n * k).reshape(n, k)
    F = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1)
    F = F[keep] if keep is not None else F.reshape(-1, 4)
    used = np.zeros(n * k, bool); used[F.reshape(-1)] = True
    re_ = np.cumsum(used) - 1
    o = raw_mesh(name, P.reshape(-1, 3)[used], re_[F], mat, None, True)
    if rust is not None and len(o.data.vertices) == int(used.sum()):
        _attr(o, "rusty", np.broadcast_to(rust, (n, k)).reshape(-1)[used])
    if thick:
        md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = thick
    return o


def _halfw(x):
    a = np.abs(x)
    return W_ / 2 * (1 - 0.035 * _smooth(0.9, H2, a) - 0.115 * np.clip((a - (H2 - 0.30)) / 0.30, 0, 1) ** 2.6)


def _deck(x):
    """Kaput ve bagaj üst çizgisi."""
    return np.interp(x, [-H2, -H2 + 0.06, -1.30, 0.86, 1.7, H2 - 0.07, H2], [0.76, 0.825, 0.875, 0.895, 0.835, 0.775, 0.71])


# ------------------------------------------------------------------ malzeme
def _layers(b, v, soot):
    n = lambda s, d=6, r=0.65: b.noise(v, s, d, r)
    ramp = lambda q, lo, hi: (lambda r: (b.link(q, r.inputs[0]), r.outputs[0])[1])(b.node("ShaderNodeMapRange", i_From_Min=lo, i_From_Max=hi))
    return n, ramp


def mat_burnt(name="car_burnt"):
    """Yanmış sac: pas kahvesi, kabarmış koyu tufal, külrengi yanık astar, cam çevresinde is."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    b = MB(name); v = common._obj_vec(b); n, ramp = _layers(b, v, True)
    T = common._tex_layer(b, v, "rusty_metal_03", 0.9, (0.60, 0.44, 0.35), 0.2)
    C = common._tex_layer(b, v, "rust_coarse_01", 0.7, (0.34, 0.25, 0.20), 0.2)
    G = common._tex_layer(b, v, "metal_plate_02", 1.0, (0.62, 0.60, 0.57), 0.2)
    m1 = ramp(b.math("ADD", b.math("MULTIPLY", n(2.1), 0.7), b.math("MULTIPLY", n(17.0, 4), 0.3)), 0.47, 0.56)
    m2 = ramp(b.math("ADD", b.math("MULTIPLY", n(1.5, 7, 0.7), 0.72), b.math("MULTIPLY", n(23.0, 3), 0.28)), 0.515, 0.585)
    col = b.mix(m1, T["col"], C["col"])
    col = b.mix(b.math("MULTIPLY", m2, 0.86), col, G["col"])                                    # yanmış astar, kül
    st = b.node("ShaderNodeMapping"); st.inputs["Scale"].default_value = (11.0, 11.0, 1.0); b.link(v, st.inputs[0])
    col = b.mix(b.math("MULTIPLY", ramp(b.noise(st.outputs[0], 1.0, 6, 0.65), 0.5, 0.72), 0.55), col, (0.035, 0.022, 0.016))   # akıntı
    at = b.node("ShaderNodeAttribute", attribute_name="rusty")
    col = b.mix(b.math("MULTIPLY", at.outputs["Fac"], 0.8), col, (0.018, 0.016, 0.015))          # is
    b.set("Base Color", col); b.set("Roughness", 0.93); b.set("Metallic", 0.05)
    b.bump(b.math("ADD", b.math("ADD", T["h"], b.math("MULTIPLY", n(46.0, 4), 0.55)), b.math("MULTIPLY", m2, 0.5)), 0.6, 0.006)
    return b.mat


def mat_paint(name, color, wear=0.5):
    """Yıllarca açıkta kalmış boya: solmuş, tozlu; pas kenardan, delikten ve etekten yürür, akıntı bırakır."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    b = MB(name); v = common._obj_vec(b); n, ramp = _layers(b, v, False)
    T = common._tex_layer(b, v, "rusty_metal_03", 0.8, (0.62, 0.45, 0.36), 0.2)
    D = common._tex_layer(b, v, "dirt", 1.4, (0.55, 0.50, 0.42), 0.0)
    ge = b.node("ShaderNodeNewGeometry"); po = ramp(ge.outputs["Pointiness"], 0.515, 0.56)
    at = b.node("ShaderNodeAttribute", attribute_name="rusty")
    q = b.math("ADD", b.math("MULTIPLY", n(2.3, 7, 0.7), 0.62), b.math("MULTIPLY", n(19.0, 4), 0.38))
    q = b.math("ADD", q, b.math("ADD", b.math("MULTIPLY", at.outputs["Fac"], 0.30), b.math("MULTIPLY", po, 0.10)))
    mr = ramp(q, 0.70 - wear * 0.24, 0.735 - wear * 0.24)
    halo = ramp(q, 0.60 - wear * 0.24, 0.72 - wear * 0.24)
    fade = b.mix(b.math("MULTIPLY", n(1.1, 5), 0.8), color, tuple(c * 0.62 + 0.10 for c in color))
    up = b.node("ShaderNodeSeparateXYZ"); b.link(ge.outputs["Normal"], up.inputs[0])
    fade = b.mix(b.math("MULTIPLY", ramp(up.outputs["Z"], 0.5, 1.0), 0.45), fade, tuple(c * 0.45 + 0.20 for c in color))      # güneş yanığı üst yüzeyler
    fade = b.mix(b.math("MULTIPLY", halo, 0.55), fade, (0.115, 0.062, 0.036))                    # pasın boyaya sızması
    st = b.node("ShaderNodeMapping"); st.inputs["Scale"].default_value = (13.0, 13.0, 0.9); b.link(v, st.inputs[0])
    fade = b.mix(b.math("MULTIPLY", ramp(b.noise(st.outputs[0], 1.0, 6, 0.68), 0.52, 0.72), 0.6), fade, (0.085, 0.052, 0.034))
    col = b.mix(mr, fade, T["col"])
    col = b.mix(b.math("MULTIPLY", ramp(n(1.6, 5, 0.6), 0.42, 0.72), 0.5), col, D["col"])
    b.set("Base Color", col)
    rn = b.node("ShaderNodeMix", data_type="FLOAT"); b.link(mr, rn.inputs[0]); rn.inputs[2].default_value = 0.46; rn.inputs[3].default_value = 0.92
    b.set("Roughness", rn.outputs[0]); b.set("Metallic", 0.05)
    b.bump(b.math("ADD", b.math("MULTIPLY", b.math("MULTIPLY", T["h"], mr), 0.7), b.math("ADD", b.math("MULTIPLY", mr, -0.6), b.math("MULTIPLY", n(60.0, 2), 0.05))), 0.55, 0.006)
    return b.mat


def _mats():
    g = lambda nm, c, r, me=0.0: bpy.data.materials.get(nm) or mat_simple(nm, c, r)
    M = {"hole": g("car_hole", (0.004, 0.004, 0.004), 0.9), "rubber": g("car_rubber", (0.022, 0.021, 0.020), 0.86), "trim": g("car_trim", (0.05, 0.048, 0.045), 0.7),
         "lens": g("car_lens", (0.30, 0.31, 0.30), 0.18), "tail": g("car_tail", (0.12, 0.012, 0.010), 0.3), "amber": g("car_amber", (0.24, 0.09, 0.012), 0.3), "chip": g("car_chip", (0.16, 0.15, 0.14), 0.5)}
    if "car_glass" in bpy.data.materials:
        M["glass"] = bpy.data.materials["car_glass"]
    else:
        b = MB("car_glass"); b.set("Base Color", (0.30, 0.36, 0.35)); b.set("Roughness", 0.16); b.set("Alpha", 0.45); M["glass"] = b.mat
    if "car_chrome" in bpy.data.materials:
        M["chrome"] = bpy.data.materials["car_chrome"]
    else:                                                             # matlaşmış, paslanmış krom
        b = MB("car_chrome"); v = common._obj_vec(b); q = b.noise(v, 9.0, 6, 0.7)
        r = b.node("ShaderNodeMapRange", i_From_Min=0.47, i_From_Max=0.60); b.link(q, r.inputs[0])
        b.set("Base Color", b.mix(r.outputs[0], (0.27, 0.265, 0.255), (0.10, 0.052, 0.030))); b.set("Metallic", 0.55); b.set("Roughness", 0.55); b.bump(q, 0.3, 0.004)
        M["chrome"] = b.mat
    return M


# ------------------------------------------------------------------ parçalar
def _tyre(x, y, r, M, flat, out, rs):
    """Dişli lastik + delikli sac jant; flat: patlak (alt kısım yayılmış)."""
    n, k = 72, 15
    a = np.linspace(0, 2 * math.pi, n + 1); t = np.linspace(0, 2 * math.pi, k + 1)
    A_, T_ = np.meshgrid(a, t, indexing="ij")
    cy, cr = 0.088 * np.sign(np.cos(T_)) * np.abs(np.cos(T_)) ** 0.55, 0.062 * np.sign(np.sin(T_)) * np.abs(np.sin(T_)) ** 0.6
    R = r - 0.062 + cr + 0.006 * (np.sin(A_ * 36) > 0) * (np.sin(T_) > 0.75)
    X, Z = R * np.cos(A_), R * np.sin(A_)
    lo = -r + (0.055 if flat else 0.012)
    sq = np.clip(lo - Z, 0, 1); cy = cy * (1 + sq * (9 if flat else 3)); Z = np.maximum(Z, lo)
    ty = grid("tyre", np.stack([X, cy, Z], -1), None, M["rubber"]); parts = [ty]
    ri = r - 0.115
    q = np.linspace(0, 1, 12); A2, Q = np.meshgrid(a, q, indexing="ij")                 # jant tabağı: çukur, göbek, on delik
    prof = np.interp(Q, [0, 0.18, 0.34, 0.5, 0.80, 0.90, 1.0], [0.045, 0.045, 0.012, 0.0, 0.030, 0.035, 0.066])
    RR = Q * (ri + 0.02)
    hole = (Q[:-1, :-1] > 0.5) & (Q[:-1, :-1] < 0.75) & (np.sin(A2[:-1, :-1] * 10) > 0.35)
    for s in (1,):
        d = grid("rim", np.stack([RR * np.cos(A2), s * (prof + 0.012) * out, RR * np.sin(A2)], -1), ~hole, M["rim"]); parts.append(d)
        parts.append(cyl_obj("rimback", 0, 0, 0, ri, 0.05, M["hole"], "y", seg=28))
    for o in parts:
        o.location = (x, -y, r - (0.045 if flat else 0.0))
    return parts


def _bare(x, y, M, out):
    """Lastiği yanmış jant: çember, tel kordonlar."""
    r = 0.205; P = [cyl_obj("rimr", x, y, r, r, 0.15, M["rim"], "y", seg=40)]
    P += [cyl_obj("rimr", x, y + out * 0.078, r, r * 0.86, 0.01, M["hole"], "y", seg=36), cyl_obj("rimd", x, y + out * 0.07, r, r * 0.80, 0.035, M["rim"], "y", seg=32, bev=0.012), cyl_obj("rimh", x, y + out * 0.095, r, 0.055, 0.03, M["rim"], "y", seg=18, bev=0.01)]
    for q in (-0.076, 0.076):
        a = np.linspace(0, 2 * math.pi, 33); P.append(tube("lip", [(x + (r + 0.008) * math.cos(t), y + q, r + (r + 0.008) * math.sin(t)) for t in a], 0.012, M["rim"], bez=False, res=1))
    return P


def _place(P, q, dx=0.0):
    return P


def wreck_car(x, y, rot, body, seed=1, burnt=True, hood="open", door="open", z=0.0, lean=(0.0, 0.0), flats=None, crush=0.0, holes=26):
    """body: kaporta malzemesi. hood: open | shut | none. door: open | shut | none (sürücü tarafı, +y izleyiciye bakan yan)."""
    rs = random.Random(seed); M = _mats(); M["rim"] = mat_burnt() if burnt else M["chrome"]
    root = bpy.data.objects.new("car", None); link(root, props_coll)
    O = []
    in_ = mat_burnt() if burnt else body
    # ---- gövde yanları: x boyunca, t: etek -> omuz -> güverte kenarı
    nx = 330
    xs = np.linspace(-H2, H2, nx + 1)
    tz = np.concatenate([np.linspace(0, 0.80, 44), np.linspace(0.81, 1.0, 14)[1:]])
    for s in (-1, 1):
        X, T = np.meshgrid(xs, tz, indexing="ij")
        hw, dk = _halfw(X), _deck(X)
        zlo = 0.205 + 0.05 * _smooth(1.75, H2, np.abs(X))
        # kesit: alt içe dönük, 0.55'te en geniş, altta marşpiyel basamağı, bel çizgisinde kırılma, üstte 6 cm'lik omuz
        t1 = np.clip(T / 0.80, 0, 1)
        Z = zlo + (dk - 0.055 - zlo) * t1
        h = (Z - 0.2) / 0.66
        Y = hw * (1 - 0.055 * np.clip(0.45 - h, 0, 1) ** 1.3 - 0.030 * np.clip(h - 0.55, 0, 1) ** 1.2)
        Y = Y - 0.014 * (Z < 0.285) + 0.012 * np.exp(-((Z - 0.63) / 0.013) ** 2)
        f = np.clip((T - 0.80) / 0.20, 0, 1) * math.pi / 2                 # omuz yuvarlağı
        Y = Y - 0.060 * (1 - np.cos(f)); Z = Z + 0.055 * np.sin(f)
        fr = _smooth(H2 - 0.02, H2, np.abs(X)); X = X - np.sign(X) * 0.0 * fr
        # çamurluk ağzı: dışa kıvrık dudak
        keep = np.ones((nx, len(tz) - 1), bool)
        cx, cz = (X[:-1, :-1] + X[1:, 1:]) / 2, (Z[:-1, :-1] + Z[1:, 1:]) / 2
        for wx in WX:
            r = np.hypot(X - wx, (Z - 0.30) * 1.03)
            keep &= np.hypot(cx - wx, (cz - 0.30) * 1.03) > RA
            Y = Y + 0.020 * np.exp(-((r - RA - 0.012) / 0.020) ** 2) + 0.012 * np.exp(-((r - RA - 0.05) / 0.06) ** 2)
            sn = np.abs(r - RA) < 0.014
            X = np.where(sn, wx + (X - wx) / np.maximum(r, 1e-3) * RA, X); Z = np.where(sn, 0.30 + (Z - 0.30) / np.maximum(r, 1e-3) * RA, Z)
        gap = np.zeros_like(X)
        for (a, b_) in DOORS:                                                  # kapı aralığı
            for e in (a, b_):
                gap = np.maximum(gap, np.exp(-((X - e) / 0.0085) ** 2) * (Z > 0.27))
            gap = np.maximum(gap, np.exp(-((Z - 0.275) / 0.007) ** 2) * (X > a) * (X < b_))
        gap = np.maximum(gap, np.exp(-((X - 1.70 - 0.0 * Z) / 0.007) ** 2) * (Z > 0.45) * 0.6)
        n1 = fbm(X, Z, 1.3, 4, seed + (7 if s > 0 else 0)) - 0.5; n2 = fbm(X, Z, 5.5, 3, seed + 3) - 0.5
        dent = np.abs(n1) * (0.075 if burnt else 0.045) + np.maximum(n2 - 0.12, 0) * (0.09 if burnt else 0.045)
        for _ in range(4):                                                     # darbe göçükleri
            dx, dz, dr = rs.uniform(-1.9, 1.9), rs.uniform(0.3, 0.75), rs.uniform(0.10, 0.26)
            dent = dent + rs.uniform(0.015, 0.045) * np.exp(-(((X - dx) / dr) ** 2 + ((Z - dz) / (dr * 0.7)) ** 2) * 1.6)
        Y = Y - dent - 0.022 * gap
        # pasın yediği etek ve çamurluk dipleri
        eat = fbm(cx, cz, 3.2, 5, seed + 31, 0.62) + 0.42 * np.clip((cz - 0.21) / 0.22, 0, 1)
        keep &= eat > (0.40 if burnt else 0.36)
        if s > 0 and door != "shut":
            keep &= ~((cx > DOORS[0][0]) & (cx < DOORS[0][1]) & (cz > 0.28))
        soot = np.clip((Z - 0.72) / 0.2, 0, 1) * _smooth(0.42, 0.62, fbm(X, Z, 2.0, 4, seed + 11)) * (np.abs(X) < 1.5)
        rst = soot if burnt else np.clip(gap * 0.8 + _smooth(0.42, 0.22, Z) * 0.9 + 0.7 * sum(np.exp(-((np.hypot(X - w_, Z - 0.3) - RA) / 0.05) ** 2) for w_ in WX), 0, 1)
        O.append(grid("side", np.stack([X, s * Y, Z], -1), keep, body, 0.012, rst))
        # kapı kolu, yan çıta, benzin kapağı
        for (a, b_) in DOORS:
            if s > 0 and door != "shut" and b_ > 0.5:
                continue
            yy = float(_halfw(a + 0.12)) * 0.985
            O.append(raw_box(a + 0.13, s * (yy + 0.004), 0.715, 0.13, 0.022, 0.024, M["chrome"], bev=0.006))
            O.append(raw_box(a + 0.13, s * (yy - 0.004), 0.692, 0.15, 0.012, 0.03, M["hole"]))
        # mermi delikleri: kavlamış boya halkası, ortası kara
        for _ in range(holes if s > 0 else holes // 3):
            hx, hz = rs.gauss(rs.choice((-0.6, 0.5, 1.6)), 0.35), rs.uniform(0.36, 0.80)
            if abs(hx) > 1.95 or min(math.hypot(hx - w_, hz - 0.3) for w_ in WX) < RA + 0.05 or (s > 0 and door != "shut" and DOORS[0][0] < hx < DOORS[0][1]):
                continue
            i, j = int(np.argmin(np.abs(xs - hx))), int(np.argmin(np.abs(Z[nx // 2] - hz)))
            py = float(Y[i, j])
            O.append(cyl_obj("chip", hx, s * (py + 0.001), hz, rs.uniform(0.016, 0.026), 0.004, M["chip"], "y", seg=9)); O.append(cyl_obj("hole", hx, s * (py + 0.004), hz, rs.uniform(0.008, 0.012), 0.004, M["hole"], "y", seg=8))
    # ---- güverteler: kaput, bagaj, ön cam altı
    def deck(xa, xb, nm, ed=0.060, lift=0.0, hinge=0.0, buckle=0.0, gapfront=True):
        n, k = max(12, int((xb - xa) / 0.02)), 65
        X, T = np.meshgrid(np.linspace(xa, xb, n + 1), np.linspace(-1, 1, k), indexing="ij")
        hw = _halfw(X) * (1 - 0.030 * 0.45 ** 1.2) - ed - 0.004
        Y = T * hw
        Z = _deck(X) + 0.030 * (1 - T ** 2) + 0.010 * np.exp(-((np.abs(T) - 0.52) / 0.05) ** 2) - 0.010 * np.exp(-((np.abs(T) - 1.0) / 0.03) ** 2)
        d1 = fbm(X, Y, 1.4, 4, seed + 3) - 0.5
        Z = Z - np.abs(d1) * (0.10 if burnt else 0.06) * (1 - T ** 2)
        if buckle:                                                             # kaput bel verip katlanmış
            bx_ = xa + (xb - xa) * 0.52 + 0.10 * T
            Z = Z + buckle * np.exp(-((X - bx_) / 0.05) ** 2) * (0.6 + 0.8 * fbm(X, Y, 3.0, 3, seed + 5)) + buckle * 0.9 * np.clip(1 - np.abs(X - bx_) / 0.42, 0, 1)
        P = np.stack([X, Y, Z], -1)
        if lift:
            c, s_ = math.cos(lift), math.sin(lift); z0 = float(_deck(np.array(hinge)))
            q = P - np.array([hinge, 0, z0]); P = np.stack([hinge + q[..., 0] * c - q[..., 2] * s_, q[..., 1], z0 + q[..., 0] * s_ + q[..., 2] * c], -1)
        R = np.clip(np.exp(-((np.abs(T) - 1) / 0.06) ** 2) * 0.8 + np.exp(-((X - xb) / 0.06) ** 2) * 0.8 + np.exp(-((X - xa) / 0.05) ** 2) * 0.6, 0, 1) * (0.0 if burnt else 1.0)
        o = grid(nm, P, None, body, 0.012, R)
        O.append(o)
        return P
    deck(-H2 + 0.035, CAB[0] - 0.05, "trunk")
    deck(CAB[1] - 0.02, CAB[1] + 0.09, "cowl")
    hx0 = CAB[1] + 0.105
    if hood == "open":
        P = deck(hx0, H2 - 0.05, "hood", lift=rs.uniform(0.78, 0.98), hinge=hx0, buckle=0.035)
        # kaputun iç kaburgası ve destek çubuğu
        q = P[int(len(P) * 0.62), 6]; O.append(tube("prop", [(1.85, -0.62, 0.72), tuple(q + np.array([0, 0.02, -0.02]))], 0.008, M["trim"], bez=False))
    elif hood == "shut":
        deck(hx0, H2 - 0.05, "hood", buckle=crush)
    if hood != "shut":
        _engine(O, M, in_, rs)
    # ---- ön ve arka yüz
    for s in (1, -1):
        k, n = 61, 27
        T, Q = np.meshgrid(np.linspace(-1, 1, k), np.linspace(0, 1, n), indexing="ij")
        hw = float(_halfw(np.array(H2))) - 0.012
        zt = float(_deck(np.array(s * H2))) - 0.004; Z = 0.30 + (zt - 0.30) * Q
        X = H2 + 0.028 * (1 - T ** 2) - 0.045 * np.abs(T) ** 7 + 0.018 * np.sin(Q * math.pi) - 0.030 * np.clip(Q - 0.86, 0, 1) / 0.14 * 0.6
        X = X - np.abs(fbm(T * hw, Z, 1.6, 4, seed + (17 if s > 0 else 18)) - 0.5) * 0.11
        cT, cZ = (T[:-1, :-1] + T[1:, 1:]) / 2, (Z[:-1, :-1] + Z[1:, 1:]) / 2
        keep = np.ones(cT.shape, bool)
        if s > 0:
            keep &= ~((np.abs(cT) < 0.50) & (cZ > 0.50) & (cZ < 0.645)) & ~((np.abs(cT) > 0.545) & (np.abs(cT) < 0.93) & (cZ > 0.495) & (cZ < 0.65))
        O.append(grid("face", np.stack([s * X, T * hw, Z], -1), keep, body, 0.012, np.zeros_like(X) if burnt else _smooth(0.45, 0.30, Z)))
        O.append(raw_box(s * (H2 - 0.13), 0, 0.32, 0.03, W_ * 0.84, 0.36, M["hole"]))
        # tampon: çelik kuşak, uçları kıvrık, lastik fitilli
        a = np.linspace(-1, 1, 25); sag = rs.uniform(-0.05, 0.05); off = rs.uniform(-0.03, 0.03)
        for (rr, dx, zz, mt) in ((0.052, 0.085, 0.425, M["chrome"] if not burnt else in_), (0.016, 0.135, 0.43, M["rubber"])):
            P = np.array([(s * (H2 + dx - 0.16 * abs(t) ** 6 - 0.03 * t * t), t * (hw + 0.045), zz + sag * t + off) for t in a])
            pr = np.linspace(0, 2 * math.pi, 13)
            G_ = np.stack([np.stack([P[:, 0] + s * rr * 0.55 * np.cos(q), P[:, 1], P[:, 2] + rr * np.sin(q)], -1) for q in pr], 1)
            O.append(grid("bumper", G_, None, mt, 0.0, np.zeros(G_.shape[:2])))
        if s > 0:
            for zz in np.linspace(0.515, 0.632, 6):                            # ızgara çıtaları, biri kopuk
                if rs.random() < 0.85:
                    O.append(raw_box(H2 - 0.02, rs.uniform(-0.01, 0.01), zz, 0.018, 0.80, 0.008, M["trim"], rz=rs.uniform(-0.01, 0.01)))
            for q in (-1, 1):
                for r_ in (0.475, 0.660):
                    cx_ = H2 - 0.028
                    O.append(cyl_obj("bez", cx_, q * r_ * 0.985, 0.572, 0.078, 0.05, M["trim"], "x", seg=26, bev=0.006))
                    lens = rs.random() < 0.45
                    O.append(cyl_obj("lamp", cx_ + 0.022, q * r_ * 0.985, 0.572, 0.064, 0.02, M["lens"] if lens else M["hole"], "x", seg=24, bev=0.006))
                O.append(raw_box(H2 - 0.03, q * 0.745, 0.505, 0.03, 0.045, 0.12, M["amber"], bev=0.005))
            O.append(raw_box(H2 + 0.115, 0.02, 0.385, 0.006, 0.46, 0.10, M["lens"], rz=0.03, ry=0.1, bev=0.004))
        else:
            for q in (-1, 1):
                O.append(raw_box(-H2 - 0.012, q * 0.60, 0.545, 0.03, 0.27, 0.13, M["tail"] if rs.random() < 0.75 else M["hole"], bev=0.008))
                O.append(raw_box(-H2 - 0.013, q * 0.76, 0.545, 0.028, 0.05, 0.13, M["amber"], bev=0.006))
            O.append(raw_box(-H2 - 0.02, 0, 0.56, 0.008, 0.46, 0.11, M["lens"], bev=0.004))
    # ---- kabin: direkler, tavan, yağmurluk
    rw = W_ * 0.405; by = float(_halfw(np.array(0.0))) * 0.955 - 0.055
    sagz = rs.uniform(0.02, 0.05) if burnt else 0.012

    def strip(a0, a1, b0, b1, nm, crv=0.02):
        """İki kenar çizgisi arasında sac direk."""
        n = 14; t = np.linspace(0, 1, n)[:, None]
        A0, A1, B0, B1 = (np.array(q, float) for q in (a0, a1, b0, b1))
        E0, E1 = A0 + (B0 - A0) * t, A1 + (B1 - A1) * t
        q = np.linspace(0, 1, 7)
        G_ = np.stack([E0 + (E1 - E0) * w for w in q], 1)
        sgn = np.sign(A0[1]) or 1
        G_[..., 1] += sgn * crv * (np.sin(q * math.pi))[None] + sgn * 0.02 * np.sin(t * math.pi) + (fbm(t * 3 + seed, q[None] * 2, 1.2, 3, seed + 9) - 0.5) * 0.02
        O.append(grid(nm, G_, None, body, 0.018, np.full(G_.shape[:2], 0.55 if burnt else 0.15)))
    for s in (-1, 1):
        zr = ROOF - 0.05
        strip((CAB[1] + 0.03, s * by, BELT - 0.02), (CAB[1] - 0.05, s * by, BELT - 0.02), (RX[1] + 0.06, s * rw, zr), (RX[1] - 0.005, s * rw, zr), "apil")
        strip((-0.075, s * by, BELT - 0.02), (-0.145, s * by, BELT - 0.02), (-0.13, s * rw, zr), (-0.18, s * rw, zr), "bpil")
        strip((CAB[0] + 0.30, s * by, BELT - 0.02), (CAB[0] - 0.04, s * by, BELT - 0.02), (RX[0] + 0.12, s * rw, zr), (RX[0] - 0.05, s * rw, zr), "cpil")
        # pencere altı fitili ve kapı üst çerçevesi
        O.append(tube("sill", [(CAB[1] - 0.04, s * (by + 0.035), BELT - 0.012), (0, s * (by + 0.045), BELT - 0.010), (CAB[0] + 0.28, s * (by + 0.035), BELT - 0.012)], 0.011, M["trim"]))
        O.append(tube("drip", [(CAB[1] + 0.02, s * (by + 0.012), BELT), (RX[1] + 0.05, s * (rw + 0.018), ROOF - 0.052), (RX[0], s * (rw + 0.018), ROOF - 0.052), (CAB[0] + 0.05, s * (by + 0.012), BELT)], 0.010, M["chrome"] if not burnt else in_, bez=False))
        # ledge: omuzdan pencereye
        X, Q = np.meshgrid(np.linspace(CAB[0] - 0.06, CAB[1] + 0.04, 60), np.linspace(0, 1, 4), indexing="ij")
        yo = _halfw(X) * (1 - 0.030 * 0.45 ** 1.2) - 0.062
        O.append(grid("ledge", np.stack([X, s * (yo - Q * 0.045), _deck(X) - Q ** 2 * 0.03], -1), None, body, 0.0, np.full(X.shape, 0.5 if burnt else 0.2)))
    X, T = np.meshgrid(np.linspace(RX[0] - 0.07, RX[1] + 0.09, 64), np.linspace(-1, 1, 51), indexing="ij")
    Z = ROOF + 0.030 * (1 - T ** 2) - 0.050 * np.abs(T) ** 9 - 0.03 * np.exp(-((X - RX[1] - 0.09) / 0.05) ** 2) - 0.03 * np.exp(-((X - RX[0] + 0.07) / 0.05) ** 2)
    Z = Z - np.clip(fbm(X, T, 1.0, 4, seed + 13) - 0.45, 0, 1) * (0.62 if burnt else 0.16) * (1 - T ** 2) - sagz * (1 - T ** 2)
    Z = Z + 0.006 * np.sin(np.clip((np.abs(T) - 0.15) / 0.6, 0, 1) * math.pi * 6) * (1 - T ** 2)
    O.append(grid("roof", np.stack([X, T * (rw + 0.012), Z], -1), None, body, 0.016, (np.clip(np.exp(-((np.abs(T) - 1) / 0.10) ** 2) * 0.8 + np.exp(-((X - RX[1] - 0.09) / 0.07) ** 2), 0, 1) if not burnt else np.exp(-((np.abs(T) - 1) / 0.16) ** 2) * 0.8)))
    # cam kırıkları: çerçevede sivri kalıntılar
    def shards(p0, p1, up, n, hmax):
        p0, p1, up = (np.array(q, float) for q in (p0, p1, up))
        for _ in range(n):
            t = rs.random(); c = p0 + (p1 - p0) * t; w = rs.uniform(0.02, 0.16); d = (p1 - p0) / np.linalg.norm(p1 - p0)
            V = [tuple(c - d * w), tuple(c + d * w), tuple(c + d * rs.uniform(-w, w) + up * rs.uniform(0.25, 1.0) * hmax)]
            O.append(raw_mesh("shard", V, [(0, 1, 2)], M["glass"]))
    ws = np.array([RX[1] - CAB[1], 0, ROOF - BELT]); ws = ws / np.linalg.norm(ws)
    if not burnt or rs.random() < 0.5:
        shards((CAB[1], -by * 0.95, BELT), (CAB[1], by * 0.95, BELT), ws, 11, 0.11)
        shards((RX[1] + 0.05, -rw * 0.95, ROOF - 0.05), (RX[1] + 0.05, rw * 0.95, ROOF - 0.05), -ws, 6, 0.09)
        for s in (-1, 1):
            shards((-0.85, s * by, BELT - 0.01), (0.7, s * by, BELT - 0.01), (0, 0, 1), 5, 0.06)
    # ---- iç: taban, torpido, direksiyon, koltuk iskeletleri
    O.append(raw_box(0, 0, 0.215, L_ * 0.90, W_ * 0.86, 0.03, in_)); O.append(raw_box(-0.1, 0, 0.24, 1.9, 0.26, 0.13, in_, bev=0.05))
    O.append(raw_box(CAB[1] - 0.13, 0, 0.60, 0.30, W_ * 0.84, 0.24, M["trim"], bev=0.05)); O.append(raw_box(CAB[1] - 0.29, -0.36, 0.72, 0.05, 0.40, 0.12, M["hole"], bev=0.02))
    O.append(raw_box(CAB[0] - 0.02, 0, 0.30, 0.03, W_ * 0.84, 0.50, in_))
    a = np.linspace(0, 2 * math.pi, 29); c0 = np.array([CAB[1] - 0.43, -0.36, 0.87]); tl = 0.45
    ring = [tuple(c0 + 0.185 * np.array([-math.sin(q) * math.sin(tl), math.cos(q), math.sin(q) * math.cos(tl)])) for q in a]
    O.append(tube("swheel", ring, 0.012, M["trim"], bez=False)); O.append(tube("swhub", [ring[0], tuple(c0), ring[14]], 0.010, M["trim"], bez=False)); O.append(tube("swhub", [tuple(c0), (CAB[1] - 0.2, -0.36, 0.72)], 0.02, M["trim"], bez=False))
    for (rx, ry, w) in ((0.22, -0.37, 0.46), (0.22, 0.37, 0.46), (-0.62, 0.0, 1.22)):
        _seat(O, rx, ry, w, M, in_, burnt, rs)
    # ---- açık kapı: aynı kesitten kesilmiş panel, çerçeve, iç kaplama
    if door == "open":
        a, b_ = DOORS[0]
        X, T = np.meshgrid(np.linspace(a + 0.012, b_ - 0.012, 56), np.linspace(0, 1, 34), indexing="ij")
        Z = 0.285 + (BELT - 0.02 - 0.285) * T; h = (Z - 0.2) / 0.66
        Y = _halfw(X) * (1 - 0.055 * np.clip(0.45 - h, 0, 1) ** 1.3 - 0.030 * np.clip(h - 0.55, 0, 1) ** 1.2) + 0.012 * np.exp(-((Z - 0.63) / 0.013) ** 2) - 0.05 * np.clip((T - 0.93) / 0.07, 0, 1) ** 2
        Y = Y - np.abs(fbm(X, Z, 1.8, 4, seed + 51) - 0.5) * 0.09
        ang = rs.uniform(0.85, 1.15); y0 = float(Y[-1, 10]) - 0.02; c, s_ = math.cos(ang), math.sin(ang)

        def swing(P):                                                          # menteşe ön kenarda
            P = np.asarray(P, float); q = P - np.array([b_, y0, 0]); return np.stack([b_ + q[..., 0] * c + q[..., 1] * s_, y0 - q[..., 0] * s_ + q[..., 1] * c, q[..., 2] - 0.02 * np.abs(q[..., 0])], -1)
        O.append(grid("door", swing(np.stack([X, Y, Z], -1)), None, body, 0.012, np.zeros_like(X) if burnt else np.clip(_smooth(0.45, 0.28, Z) + 0.7 * np.exp(-((X - a) / 0.05) ** 2), 0, 1)))
        O.append(grid("doorin", swing(np.stack([X, Y * 0 + float(Y.mean()) - 0.085, Z], -1)), None, in_ if burnt else M["trim"], 0.01, np.full(X.shape, 0.6)))
        for p in ([(a + 0.02, y0 - 0.03, BELT - 0.03), (-0.13, rw + 0.0, ROOF - 0.07), (RX[1] - 0.02, rw, ROOF - 0.07), (b_ - 0.03, y0 - 0.03, BELT - 0.03)],):
            O.append(tube("dframe", [tuple(q) for q in swing(p)], 0.014, body, bez=False))
        hp = swing([(a + 0.13, float(Y[8, 24]) + 0.006, 0.727)])[0]
        o = raw_box(0, 0, 0, 0.13, 0.022, 0.024, M["chrome"], bev=0.006); put(o, hp[0], hp[1], hp[2], rz=-ang); O.append(o)
    # ---- ayna (biri kopmuş), silecek, anten
    for s in (-1, 1):
        if rs.random() < 0.6:
            O.append(raw_box(CAB[1] - 0.16, s * (by + 0.14), BELT + 0.02, 0.05, 0.17, 0.10, M["trim"], rz=s * 0.2, bev=0.02))
    for q in (-0.35, 0.25):
        O.append(tube("wiper", [(CAB[1] + 0.05, q, _deck(np.array(0.9)) + 0.035), (CAB[1] - 0.06, q + 0.38, BELT + 0.09)], 0.006, M["trim"], bez=False))
    # ---- tekerlekler
    for i, wx in enumerate(WX):
        for s in (-1, 1):
            f = (rs.random() < (0.55 if burnt else 0.55)) if flats is None else flats[i * 2 + (s > 0)]
            yy = s * (W_ / 2 - 0.115)
            O += _bare(wx, yy, M, s) if (burnt and (f or s > 0)) else _tyre(wx, yy, 0.292, M, f, -s if False else 1, rs) if s < 0 else _tyre(wx, yy, 0.292, M, f, 1, rs)
            O.append(cyl_obj("well", wx, s * (W_ / 2 - 0.30), 0.34, RA - 0.01, 0.02, M["hole"], "y", seg=30))
    # yere dökülmüş cam ve boya
    for _ in range(70):
        a_, b0 = rs.gauss(0, 1.0), rs.choice((-1, 1)) * (W_ / 2 + abs(rs.gauss(0, 0.22)))
        O.append(raw_box(a_, b0, 0.012, rs.uniform(0.012, 0.035), rs.uniform(0.01, 0.03), 0.004, M["glass"], rz=rs.uniform(0, 3)))
    for o in O:
        if o is not None:
            o.parent = root
    root.location = (x, -y, z - (0.085 if burnt else 0.03)); root.rotation_euler = (lean[0], lean[1], -rot)
    return root


def _seat(O, x, y, w, M, in_, burnt, rs):
    """Yanmışsa yay iskeleti, değilse yırtık döşeme."""
    if burnt:
        for k in range(6):
            t = -w / 2 + w * k / 5
            O.append(tube("spring", [(x + 0.24, y + t, 0.42), (x, y + t, 0.45), (x - 0.22, y + t, 0.42), (x - 0.30, y + t, 0.66), (x - 0.36, y + t, 0.93)], 0.007, in_, bez=False))
        for (dx, z) in ((0.24, 0.42), (0.02, 0.45), (-0.22, 0.42), (-0.27, 0.58), (-0.32, 0.75), (-0.36, 0.93)):
            O.append(tube("spring", [(x + dx, y - w / 2, z), (x + dx, y + w / 2, z)], 0.010, in_, bez=False))
        return
    mt = bpy.data.materials.get("car_vinyl") or mat_simple("car_vinyl", (0.055, 0.040, 0.030), 0.7)
    O.append(raw_box(x, y, 0.30, 0.50, w, 0.15, mt, bev=0.05)); O.append(raw_box(x - 0.29, y, 0.40, 0.12, w * 0.98, 0.52, mt, ry=0.22, bev=0.05))
    if w < 0.8:
        O.append(raw_box(x - 0.42, y, 0.94, 0.08, 0.24, 0.13, mt, ry=0.22, bev=0.03))


def _engine(O, M, in_, rs):
    """Motor bölmesi: blok, kapak, hava filtresi, radyatör, akü, hortumlar."""
    O.append(raw_box(1.42, 0, 0.36, 0.95, 1.30, 0.03, M["hole"]))
    for s in (-1, 1):
        O.append(raw_box(1.42, s * 0.60, 0.40, 1.0, 0.16, 0.24, in_, bev=0.03))
    O.append(raw_box(1.36, -0.02, 0.38, 0.52, 0.26, 0.24, in_, bev=0.03)); O.append(raw_box(1.36, -0.02, 0.62, 0.50, 0.17, 0.07, M["trim"], bev=0.025))
    for k in range(4):
        O.append(tube("lead", [(1.18 + k * 0.12, 0.02, 0.68), (1.2 + k * 0.1, 0.16, 0.74), (1.36, 0.26, 0.60)], 0.006, M["trim"]))
        O.append(tube("manif", [(1.18 + k * 0.12, -0.12, 0.58), (1.18 + k * 0.12, -0.24, 0.55), (1.3, -0.30, 0.42)], 0.020, in_))
    O.append(cyl_obj("airf", 1.30, 0.10, 0.745, 0.15, 0.07, M["trim"], "z", seg=30, bev=0.01)); O.append(cyl_obj("airc", 1.30, 0.10, 0.785, 0.03, 0.015, M["chrome"], "z", seg=12))
    O.append(raw_box(1.88, 0, 0.36, 0.05, 0.74, 0.34, in_, bev=0.01)); O.append(raw_box(1.852, 0, 0.40, 0.008, 0.66, 0.26, M["hole"]))
    a = np.linspace(0, 2 * math.pi, 21); O.append(tube("fan", [(1.80, 0.17 * math.cos(q), 0.53 + 0.17 * math.sin(q)) for q in a], 0.012, M["trim"], bez=False))
    O.append(raw_box(1.20, 0.44, 0.52, 0.22, 0.16, 0.17, M["trim"], bev=0.01))
    for q in (0.40, 0.49):
        O.append(cyl_obj("pole", 1.20, q, 0.70, 0.012, 0.03, M["chrome"], "z", seg=10))
    O.append(tube("hose", [(1.85, 0.20, 0.66), (1.72, 0.18, 0.72), (1.60, 0.06, 0.66)], 0.026, M["rubber"])); O.append(tube("hose", [(1.85, -0.24, 0.42), (1.7, -0.28, 0.40), (1.58, -0.12, 0.45)], 0.026, M["rubber"]))
    O.append(tube("cable", [(1.20, 0.49, 0.72), (1.08, 0.40, 0.78), (1.02, 0.0, 0.72), (1.10, -0.3, 0.6)], 0.009, M["trim"]))
