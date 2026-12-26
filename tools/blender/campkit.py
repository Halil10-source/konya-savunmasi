"""Gündüz üssünün gerçekçi parçaları: ezik/paslı variller, kor yatağı, örgülü kum torbaları, benzetimle sarkıtılmış
brandalar, kırık moloz parçaları. Ölçüler metre, yerel eksen camp.py ile aynı (Blender'da y ters)."""
import bpy, hashlib, math, os, random
import numpy as np
from mathutils import Matrix, Vector
from common import *
import common
import carkit, rubblekit as RB, siperkit as SI, stonekit as SK
from ruinkit import fbm, raw_mesh, tube, raw_box, wall_x

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "heaps")
smooth = SI.smooth
_M = {}


def mats():
    if not _M:
        _M.update(SK.drum_mats())
    return _M


# ------------------------------------------------------------------ varil
DRUM = {"rust": ((0.105, 0.060, 0.038), 1.0), "rust_dk": ((0.075, 0.050, 0.038), 1.0), "blue": ((0.045, 0.095, 0.150), 0.55), "redp": ((0.185, 0.040, 0.026), 0.62),
        "green": ((0.070, 0.098, 0.062), 0.60), "yellow": ((0.330, 0.205, 0.040), 0.66), "white": ((0.40, 0.385, 0.34), 0.6)}


def drum(x, y, z=0.0, mat="rust", tipped=None, lid=True, seed=1, coll=None):
    """200 litrelik saç varil: boğumlar, göçükler, kıvrık ağız, tıpalı kapak. tipped: yatık varilin yönü (radyan)."""
    rs = random.Random(seed * 71 + 9)
    R0, H = 0.286, 0.87
    nt, nz = 112, 66
    T, Z = np.meshgrid(np.linspace(0, 2 * np.pi, nt + 1), np.linspace(0, H, nz), indexing="ij")
    n = fbm(np.cos(T) * 1.3 + 4 + seed, Z * 1.6 + np.sin(T) * 1.3, 1.6, 4, seed) - 0.5
    rr = R0 + n * 0.012
    rib = np.zeros_like(Z)
    for zc in (0.295, 0.58):
        q = np.exp(-((Z - zc) / 0.013) ** 2); rib = np.maximum(rib, q)
        rr = rr + 0.013 * q - 0.004 * np.exp(-((Z - zc) / 0.04) ** 2)
    for zc in (0.12, 0.44, 0.74):
        rr = rr + 0.0022 * np.exp(-((Z - zc) / 0.02) ** 2)
    rim = np.maximum(smooth(H - 0.020, H - 0.006, Z), 1 - smooth(0.004, 0.018, Z))
    rr = rr + 0.010 * rim
    dent = np.zeros_like(Z)
    for k in range(4 if tipped is None else 6):
        ta, za, ra, da = rs.uniform(0, 6.28), rs.uniform(0.1, 0.8), rs.uniform(0.09, 0.2), rs.uniform(0.012, 0.045)
        dt = (T - ta + np.pi) % (2 * np.pi) - np.pi
        q = np.exp(-(((dt * R0 / ra) ** 2 + ((Z - za) / (ra * 0.75)) ** 2) ** 1.4)); dent = np.maximum(dent, q); rr = rr - da * q
    Zt = Z + 0.006 * np.sin(T * 2 + seed) * (Z > H - 0.05)
    if tipped is None:
        A = np.eye(4); A[:3, 3] = (x, y, z)
    else:
        M4 = Matrix.Translation((x, y, z + 0.275)) @ Matrix.Rotation(tipped, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Rotation(rs.uniform(0, 6), 4, "Z") @ Matrix.Translation((0, 0, -H / 2))
        A = np.array(M4)
    col, wear = DRUM[mat]
    m_ = carkit.mat_burnt("ck_drum_" + mat) if wear >= 1.0 else mat_paint("ck_drum_" + mat, col, wear)

    def put(name, X, Y, Z_, rust, keep=None):
        P = np.stack([X, Y, Z_, np.ones_like(X)], -1) @ A.T
        o = carkit.grid(name, P[..., :3], keep, m_, 0.0, rust)
        if coll is not None:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
        return o
    # pas ağızda, boğum üstünde, dipte ve göçüklerde toplanır; üstten akar
    streak = fbm(T * 5, Z * 0.35, 2.2, 4, seed + 5)
    rust = 0.55 * rim + 0.30 * rib + 0.75 * np.exp(-Z / 0.09) + 0.30 * dent + 0.55 * np.clip(streak - 0.52, 0, 1) * 4 * smooth(0.35, H, Z)
    if wear >= 1.0:
        rust = rust * 0.35
    put("drum", rr * np.cos(T), rr * np.sin(T), Zt, np.clip(rust, 0, 1.3))
    U, A2 = np.meshgrid(np.array([1.0, 0.985, 0.97, 0.955, 0.94, 0.7, 0.45, 0.2, 0.0]), np.linspace(0, 2 * np.pi, nt + 1), indexing="ij")
    ri = np.interp(A2, T[:, -1], rr[:, -1])
    zt = np.interp(A2, T[:, -1], Zt[:, -1])
    if lid:
        dz = -0.014 * smooth(0.0, 1.0, (1.0 - U) / 0.045) + (fbm(U * np.cos(A2) * 2, U * np.sin(A2) * 2, 1.2, 3, seed + 2) - 0.5) * 0.022 * (U < 0.93)
        put("drum_lid", ri * U * np.cos(A2), ri * U * np.sin(A2), zt + dz, np.clip(0.9 * (U > 0.93) + 0.75 * fbm(U * np.cos(A2) * 3, U * np.sin(A2) * 3, 1.5, 4, seed + 4), 0, 1.1))
        for (bx, by, br) in ((0.17, 0.05, 0.034), (-0.18, -0.03, 0.018)):           # tıpalar
            u, a = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 2 * np.pi, 19), indexing="ij")
            prof_r, prof_z = np.interp(u, [0, 0.3, 0.5, 1], [1, 1, 0.8, 0]), np.interp(u, [0, 0.3, 0.5, 1], [0, 0.014, 0.018, 0.012])
            put("drum_bung", bx + br * prof_r * np.cos(a), by + br * prof_r * np.sin(a), H - 0.016 + prof_z, np.full(u.shape, 0.5))
    else:                                                                        # ağzı açık: iç yüz + dip suyu/katranı
        T2, Z2 = np.meshgrid(np.linspace(0, 2 * np.pi, nt + 1), np.linspace(H, H * 0.45, 20), indexing="ij")
        r2 = np.interp(T2, T[:, 0], rr[:, 30]) - 0.004
        r2 = r2 + 0.010 * smooth(H - 0.02, H, Z2)
        o = put("drum_in", r2 * np.cos(T2), r2 * np.sin(T2), Z2, np.full(T2.shape, 1.2))
        put("drum_bot", R0 * U * np.cos(A2), R0 * U * np.sin(A2), np.full(U.shape, H * 0.46), np.full(U.shape, 1.6))


# ------------------------------------------------------------------ kor
def ember_bed(x, y, z, r, rise, seed=1, logs=5, lr=(0.026, 0.045), ln=(0.32, 0.5), lift=0.05, coll=None):
    """Kül, sönmekte olan köz ve kararmış odunlar."""
    M = mats(); rs = random.Random(seed)
    U, A = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 2 * np.pi, 72), indexing="ij")
    w = 1 + 0.10 * np.sin(3 * A + seed) + 0.06 * np.sin(7 * A + 2 * seed)
    ex, ey = x + r * U * w * np.cos(A), y + r * U * w * np.sin(A)
    ez = z + rise * (1 - U ** 2) + (fbm(ex, ey, 9.0, 4, seed + 9) - 0.5) * 0.10 * (1 - U ** 6) + (fbm(ex, ey, 26.0, 2, seed + 3) - 0.5) * 0.03
    i3 = np.arange(U.size).reshape(U.shape)
    raw_mesh("embers", np.stack([ex, ey, ez], -1).reshape(-1, 3), np.stack([i3[:-1, :-1], i3[1:, :-1], i3[1:, 1:], i3[:-1, 1:]], -1).reshape(-1, 4), M["ember"], coll, True)
    for k in range(logs):
        a = k * 6.283 / max(1, logs) * 1.618 + rs.uniform(-0.6, 0.6); L = rs.uniform(*ln); a2 = a + math.pi + rs.uniform(-0.8, 0.8); q = rs.uniform(0.05, 0.55) * r
        p0 = np.array([x + q * math.cos(a2), y + q * math.sin(a2), z + rise + lift * rs.uniform(0.3, 1.5)])
        p1 = np.array([x + L * math.cos(a), y + L * math.sin(a), z + rs.uniform(0.0, 0.05)])
        mid = (p0 + p1) / 2 + np.array([rs.uniform(-0.015, 0.015), rs.uniform(-0.015, 0.015), rs.uniform(0, 0.015)])
        tube("log", [tuple(p0), tuple(mid), tuple(p1)], rs.uniform(*lr), M["char"] if rs.random() < 0.88 else M["wood"], coll, bez=False)


def burn_drum(x, y, seed=3, z=0.0, wood=True):
    """Ateş varili; (alevin z'si) döner."""
    M = dict(mats())
    before = set(bpy.data.objects)
    top = SK.burn_drum(x, y, M, seed)
    if not wood:
        for o in [o for o in bpy.data.objects if o not in before and o.name.startswith("wood")]:
            bpy.data.objects.remove(o, do_unlink=True)
    if z:
        for o in bpy.data.objects:
            if o not in before:
                o.location.z += z
    return z + top


# ------------------------------------------------------------------ kum torbası
def _par(o, parent):
    if o is not None and parent is not None:
        o.parent = parent
    return o


def bag_wall(pts, rows, seed=1, z=0.0, coll=None, parent=None, gaps=0.3, wide=False):
    """Kırık çizgi boyunca örülmüş siper; alttakine yayılan torbalar. wide: dipte ikinci sıra."""
    rs = random.Random(seed)
    P = np.array(pts, float); seg = np.linalg.norm(np.diff(P, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]; tot = cum[-1]
    at = lambda d: (np.interp(d, cum, P[:, 0]), np.interp(d, cum, P[:, 1]))
    h = SI.Heap(P[:, 0].min() - 0.7, P[:, 0].max() + 0.7, P[:, 1].min() - 0.7, P[:, 1].max() + 0.7, 0.02, z)
    for r in range(rows):
        L = 0.50; d = L * (0.5 if r % 2 == 0 else 0.98) - 0.02 * r
        while d < tot - 0.12 or (d < tot + 0.12 and r % 2 == 0):
            x, y = at(d); x2, y2 = at(d + 0.05); x1, y1 = at(d - 0.05); an = math.atan2(y2 - y1, x2 - x1)
            if not (r == rows - 1 and rows > 2 and rs.random() < gaps):
                for off in ((-0.14, 0.14) if wide and r < rows // 2 else (0.0,)):
                    nx, ny = -math.sin(an) * off, math.cos(an) * off
                    _par(SI.put_bag(h, x + nx + rs.gauss(0, 0.012), y + ny + rs.gauss(0, 0.02), an + rs.gauss(0, 0.07), rs, coll, L=L, W=0.30, H=0.15,
                                    full=rs.uniform(0.86, 1.0)), parent)
            d += L * 0.93 * rs.uniform(0.96, 1.05)
    return h


def bag_ring(cx, cy, z, r, rows, gap=None, from_row=2, seed=5, coll=None, parent=None):
    """Kule üstü çember; gap: (açı, yarı genişlik) üst sıralarda namlu boşluğu."""
    rs = random.Random(seed)
    h = SI.Heap(cx - r - 0.6, cx + r + 0.6, cy - r - 0.6, cy + r + 0.6, 0.02, z)
    st = 0.47 / r
    for row in range(rows):
        n = max(5, int(round(2 * math.pi / st)))
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (row % 2)) / n + rs.gauss(0, 0.02)
            if gap and row >= from_row and abs(math.atan2(math.sin(a - gap[0]), math.cos(a - gap[0]))) < gap[1]:
                continue
            q = r - 0.012 * row
            _par(SI.put_bag(h, cx + math.cos(a) * q, cy + math.sin(a) * q, a + math.pi / 2 + rs.gauss(0, 0.06), rs, coll, L=0.52, W=0.30, H=0.145, full=rs.uniform(0.88, 1.0)), parent)


def bag_pile(pts, seed=3, z=0.0, coll=None, parent=None):
    """pts: (x, y, açı) sırayla üst üste atılan torbalar."""
    rs = random.Random(seed); P = np.array([p[:2] for p in pts], float)
    h = SI.Heap(P[:, 0].min() - 0.7, P[:, 0].max() + 0.7, P[:, 1].min() - 0.7, P[:, 1].max() + 0.7, 0.02, z)
    for (x, y, a) in pts:
        _par(SI.put_bag(h, x, y, a, rs, coll, full=rs.uniform(0.8, 1.0)), parent)


# ------------------------------------------------------------------ branda (kumaş benzetimi)
def _collider(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata([(p[0], -p[1], p[2]) for p in V], [], F); me.update()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    md = o.modifiers.new("c", "COLLISION"); o.collision.use_culling = False; o.collision.thickness_outer = 0.02; o.collision.cloth_friction = 25.0; o.collision.damping = 0.6
    return o


def grid_faces(n, k, flip=False):
    i = np.arange(n * k).reshape(n, k)
    f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    return (f[:, ::-1] if flip else f).tolist()


def drape_sim(key, P, pins, colliders=(), frames=70, mass=0.35, bend=0.6, grow=0.03, stiff=22.0, wind=0.0, drop=1.0):
    """P: (n, k, 3) başlangıç ızgarası; pins: köşe maskesi. Sonuç heaps/cl_*.npz önbelleğinde: her süreç aynı kumaşı kurar."""
    n, k = P.shape[:2]
    pins = np.asarray(pins, bool)
    sig = hashlib.md5(P.astype(np.float32).tobytes() + pins.tobytes() + repr((frames, mass, bend, grow, stiff, wind, drop)).encode() +
                      b"".join(np.asarray(V, np.float32).tobytes() for V, _ in colliders)).hexdigest()[:12]
    fn = os.path.join(CACHE, "cl_%s_%s.npz" % (key, sig))
    if os.path.exists(fn):
        return np.load(fn)["p"].astype(float)
    fs0 = sc.frame_current
    cs = [_collider("clc%d" % i, V, F) for i, (V, F) in enumerate(colliders)]
    me = bpy.data.meshes.new("cl"); me.from_pydata([(p[0], -p[1], p[2]) for p in P.reshape(-1, 3)], [], grid_faces(n, k)); me.update()
    o = bpy.data.objects.new("cl", me); sc.collection.objects.link(o)
    vg = o.vertex_groups.new(name="pin"); idx = np.nonzero(pins.reshape(-1))[0]
    if len(idx):
        vg.add([int(i) for i in idx], 1.0, "REPLACE")
    md = o.modifiers.new("cl", "CLOTH"); s = md.settings
    s.quality = 7; s.mass = mass * (P[1, 0] - P[0, 0]).dot(P[1, 0] - P[0, 0]) ** 0.5 * 1.0 + 0.02 if False else mass
    s.tension_stiffness = stiff; s.compression_stiffness = stiff; s.shear_stiffness = stiff * 0.35; s.bending_stiffness = bend
    s.tension_damping = s.compression_damping = s.shear_damping = 12.0; s.bending_damping = 1.0; s.air_damping = 3.0
    s.shrink_min = -grow; s.vertex_group_mass = "pin" if len(idx) else ""
    md.collision_settings.collision_quality = 4; md.collision_settings.distance_min = 0.012; md.collision_settings.use_self_collision = False
    md.point_cache.frame_start = 1; md.point_cache.frame_end = frames + 1
    fe = sc.frame_end; sc.frame_end = max(fe, frames + 1)
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg).to_mesh()
    Q = np.empty(len(ev.vertices) * 3, np.float32); ev.vertices.foreach_get("co", Q); Q = Q.reshape(n, k, 3).astype(float); Q[..., 1] *= -1
    o.evaluated_get(dg).to_mesh_clear()
    for q in [o] + cs:
        m_ = q.data; bpy.data.objects.remove(q, do_unlink=True); bpy.data.meshes.remove(m_)
    sc.frame_set(1); sc.frame_end = fe
    os.makedirs(CACHE, exist_ok=True); np.savez_compressed(fn, p=Q.astype(np.float16) if False else Q.astype(np.float32))
    print("kumaş", key, "z %.2f..%.2f" % (Q[..., 2].min(), Q[..., 2].max()), flush=True)
    return Q


def upsample(P, f=2):
    """Izgarayı Catmull-Rom ile sıklaştırır."""
    def ax(Q):
        n = Q.shape[0]; t = np.linspace(0, n - 1, (n - 1) * f + 1); i = np.clip(t.astype(int), 0, n - 2); u = (t - i)[:, None, None]
        g = lambda j: Q[np.clip(j, 0, n - 1)]
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        return 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
    Q = ax(P); return np.swapaxes(ax(np.swapaxes(Q, 0, 1)), 0, 1)


def mat_tarp(name, col, kind="pe", dirt=0.6):
    """kind pe: naylon branda (kat izleri, sararmış, halkalı kenar); canvas: mumlu ordu bezi (dikişler, su lekesi, küf)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    b = MB(name); v = common._obj_vec(b)
    A = lambda n: b.node("ShaderNodeAttribute", attribute_name=n)
    rng = lambda x, a, c, lo=0.0, hi=1.0: _mr(b, x, a, c, lo, hi)
    uv = b.node("ShaderNodeSeparateXYZ"); b.link(A("tuv").outputs["Vector"], uv.inputs[0]); U, V, ED = uv.outputs
    HAS = A("has").outputs["Fac"]                                 # düz ağlarda (nitelik yok) kat izi/dikiş/kenar çizilmez
    n1 = b.noise(v, 1.7, 7, 0.65); n2 = b.noise(v, 9.0, 5, 0.65)
    # güneşte solmuş geniş bölgeler
    pale = tuple(c * 0.62 + 0.085 for c in col); deep = tuple(c * 0.70 for c in col)
    c = b.mix(rng(b.math("ADD", b.math("MULTIPLY", n1, 0.75), b.math("MULTIPLY", n2, 0.25)), 0.36, 0.64), deep, pale)
    line = lambda q, per, w: rng(b.math("ABSOLUTE", b.math("SUBTRACT", b.math("FRACT", b.math("ADD", b.math("DIVIDE", q, per), 0.5)), 0.5)), 0.0, w / per, 1.0, 0.0)
    h = b.math("MULTIPLY", b.noise(v, 42.0, 3, 0.6), 0.25)
    if kind == "pe":
        T = None
        cr = b.math("MULTIPLY", HAS, b.math("MAXIMUM", line(U, 0.46, 0.012), line(V, 0.46, 0.012)))
        crb = b.math("MULTIPLY", cr, rng(n2, 0.40, 0.58))
        c = b.mix(b.math("MULTIPLY", crb, 0.55), c, tuple(q * 0.5 + 0.17 for q in col))          # kat izinde aşınmış kaplama
        h = b.math("ADD", h, b.math("MULTIPLY", cr, 0.55))
        rough = 0.52
    else:
        T = common._tex_layer(b, v, "hessian_230", 0.30, (1, 1, 1))
        bw = b.node("ShaderNodeRGBToBW"); b.link(T["col"], bw.inputs[0])
        k = rng(bw.outputs[0], 0.1, 0.6, 0.72, 1.18); c = b.mix(1.0, c, k); c.node.blend_type = "MULTIPLY"
        sm = b.math("MULTIPLY", HAS, line(U, 0.92, 0.012))
        c = b.mix(b.math("MULTIPLY", sm, 0.55), c, tuple(q * 0.35 for q in col)); h = b.math("ADD", b.math("ADD", h, b.math("MULTIPLY", sm, 0.7)), b.math("MULTIPLY", T["h"], 0.5))
        rough = 0.9
    # su lekesi: halkalı kenar
    w1 = b.noise(v, 2.4, 6, 0.6)
    ring = b.ramp(w1, [(0.44, (1, 1, 1)), (0.505, (0.82, 0.79, 0.74)), (0.53, (0.52, 0.48, 0.42)), (0.60, (0.78, 0.75, 0.70)), (0.75, (0.66, 0.62, 0.56))])
    c = b.mix(0.8, c, ring); c.node.blend_type = "MULTIPLY"
    # çukurda biriken çamur (nitelik), her yerde toz
    lo = A("low").outputs["Fac"]
    mu = rng(b.math("ADD", b.math("MULTIPLY", lo, 0.55), b.math("MULTIPLY", b.noise(v, 5.0, 6, 0.68), 0.75)), 0.52, 0.82)
    c = b.mix(b.math("MULTIPLY", mu, dirt), c, (0.075, 0.056, 0.038))
    ge = b.node("ShaderNodeNewGeometry"); nz = b.node("ShaderNodeSeparateXYZ"); b.link(ge.outputs["Normal"], nz.inputs[0])
    du = b.math("MULTIPLY", rng(nz.outputs[2], 0.45, 0.95), rng(b.noise(v, 3.3, 6, 0.66), 0.40, 0.66))
    c = b.mix(b.math("MULTIPLY", du, 0.45), c, (0.21, 0.18, 0.14))
    # kıvrılıp dikilmiş kenar + halkalar
    hem = b.math("MULTIPLY", rng(ED, 0.036, 0.041, 1.0, 0.0), HAS)
    c = b.mix(b.math("MULTIPLY", hem, 0.35), c, tuple(q * 0.45 for q in col))
    st = rng(b.math("ABSOLUTE", b.math("SUBTRACT", ED, 0.040)), 0.0015, 0.004, 1.0, 0.0)
    st = b.math("MULTIPLY", st, HAS)
    c = b.mix(b.math("MULTIPLY", st, 0.6), c, (0.02, 0.018, 0.015)); h = b.math("ADD", h, b.math("MULTIPLY", hem, 0.5))
    b.set("Base Color", c); b.set("Roughness", b.math("MINIMUM", b.math("ADD", rough, b.math("MULTIPLY", mu, 0.35)), 1.0))
    try:
        b.set("Specular IOR Level", 0.35 if kind == "pe" else 0.12)
    except Exception:
        pass
    b.bump(h, 0.5, 0.006)
    return b.mat


def _mr(b, x, a, c, lo=0.0, hi=1.0):
    nd = b.node("ShaderNodeMapRange", i_From_Min=a, i_From_Max=c, i_To_Min=lo, i_To_Max=hi); b.link(x, nd.inputs[0]); return nd.outputs[0]


def cloth_mesh(name, P, mat, seed=1, tatter=0.0, holes=(), up=2, parent=None, coll=None, wr=0.0, thick=0.004):
    """Benzetim sonucunu çizilecek ağa çevirir: sıklaştırma, ince kırışık, yırtık kenar, delik, kenar/çukur nitelikleri."""
    P = upsample(P, up) if up > 1 else P.copy()
    n, k = P.shape[:2]
    du = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, k // 2], axis=0), axis=1))]; dv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[n // 2], axis=0), axis=1))]
    U, V = np.meshgrid(du, dv, indexing="ij")
    E = np.minimum(np.minimum(U, du[-1] - U), np.minimum(V, dv[-1] - V))
    if wr:
        a, b = np.gradient(P, axis=0), np.gradient(P, axis=1); N = np.cross(a, b); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
        q = 1 - np.abs(2 * fbm(U + seed, V, 3.1, 4, seed) - 1); q = q ** 3
        P = P + N * ((q - 0.35) * wr + (fbm(U, V, 9.0, 3, seed + 1) - 0.5) * wr * 0.8)[..., None]
    lz = P[..., 2]; b_ = SI._blur(SI._blur(lz, max(2, n // 14)), max(2, n // 14)); low = np.clip((b_ - lz) * 14 + 0.35, 0, 1)
    keep = np.ones((n - 1, k - 1), bool)
    cu, cv = (U[:-1, :-1] + U[1:, 1:]) / 2, (V[:-1, :-1] + V[1:, 1:]) / 2; ce = (E[:-1, :-1] + E[1:, 1:]) / 2
    if tatter:
        keep &= ce > tatter * (fbm(cu + seed, cv, 2.6, 5, seed + 8, 0.6) * 2.2 - 1.12)
    for (hu, hv, hr) in holes:
        rr = np.hypot(cu - hu * du[-1], (cv - hv * dv[-1]) * 1.5); keep &= rr > hr * (0.45 + 1.1 * fbm(cu * 1.3, cv * 1.3, 9.0, 4, seed + 21))
    id_ = np.arange(n * k).reshape(n, k); F = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1)[keep]
    used = np.zeros(n * k, bool); used[F.reshape(-1)] = True; re_ = np.cumsum(used) - 1
    o = raw_mesh(name, P.reshape(-1, 3)[used], re_[F], mat, coll, True)
    if len(o.data.vertices) == int(used.sum()):
        o.data.attributes.new("tuv", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([U, V, E], -1).reshape(-1, 3)[used].astype(np.float32).reshape(-1))
        o.data.attributes.new("low", "FLOAT", "POINT").data.foreach_set("value", low.reshape(-1)[used].astype(np.float32))
    o.data.attributes.new("has", "FLOAT", "POINT").data.foreach_set("value", np.ones(len(o.data.vertices), np.float32))
    md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = thick; md.offset = 0
    return _par(o, parent)


def quad(c, n, k, lift=0.0):
    """Dört köşeden (a-b ön kenar, c-d arka) ızgara: ilk eksen a->b, ikinci a->d."""
    a, b, c_, d = [np.array(q, float) for q in c]
    U, V = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, k), indexing="ij"); U, V = U[..., None], V[..., None]
    P = (a * (1 - U) + b * U) * (1 - V) + (d * (1 - U) + c_ * U) * V
    P[..., 2] += lift
    return P


def hang(name, corners, mat, seed=1, n=44, k=38, grow=0.035, pins=(), frames=60, bend=0.5, **kw):
    """Köşelerinden (ve pins'teki (u, v) noktalarından) gerili, kendi ağırlığıyla sarkan branda."""
    P = quad(corners, n, k)
    rs = np.random.RandomState(seed); P[..., 2] += (fbm(P[..., 0] + seed, P[..., 1], 2.0, 3, seed) - 0.5) * 0.05
    m = np.zeros((n, k), bool)
    for (u, v) in ((0, 0), (1, 0), (1, 1), (0, 1)) + tuple(pins):
        m[int(round(u * (n - 1))), int(round(v * (k - 1)))] = True
    Q = drape_sim(name, P, m, (), frames, bend=bend, grow=grow)
    return cloth_mesh(name, Q, mat, seed, **kw), Q


# ------------------------------------------------------------------ moloz
def debris(pts, seed=1, coll=None):
    """pts: (x, y, z, boy) dağınık beton/tuğla/taş kırıkları. Boy: en uzun kenar (m)."""
    rs = np.random.RandomState(seed); r2 = random.Random(seed)
    ext = {"conc": 0.24, "lump": 0.17, "half": 0.15, "brick": 0.23, "flake": 0.24}
    for (x, y, z, s) in pts:
        u = rs.random_sample()
        if u < 0.42:
            rock(r2, (x, y, z + s * 0.12), s * 0.5, coll); continue
        k = "lump" if u < 0.64 else "conc" if u < 0.80 else "half" if u < 0.90 else "flake" if u < 0.97 else "brick"
        q = s / ext[k] if k in ("conc", "lump", "flake") else 1.0
        e = (rs.uniform(-0.5, 0.5), rs.uniform(-0.5, 0.5), rs.uniform(0, 6.28)) if k in ("flake", "conc", "brick") else None
        o = RB.piece(k, rs, (x, y, z + ext[k] * q * 0.10), min(q, 1.7), e, coll)
        c = o.color; o.color = (c[0] * 0.72, c[1] * 0.70, c[2] * 0.68, 1)            # ıslak, çamurlu saha
    protect()


# ------------------------------------------------------------------ hazır modellerin kiri
def grime_models(objs, **kw):
    d = dict(dust=0.62, sat=0.62, val=0.80, ao_k=0.55, dcol=(0.150, 0.118, 0.084)); d.update(kw)
    SI.dusty_objs(objs, **d)


# ------------------------------------------------------------------ paslı demir, ray çeliği
def mat_rusty(name, k=1.0, scale=9.0, dust=0.42):
    """Yıllarca açıkta kalmış demir: koyu kahve kabuk, yer yer açık pas tozu, üst yüzde toz. k: açıklık."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    b = MB(name); v = common._obj_vec(b)
    T = common._tex_layer(b, v, "rusty_metal_04", 0.9, (1, 1, 1), 0.3)
    n = b.noise(v, scale, 7, 0.7); n2 = b.noise(v, 1.3, 6, 0.65)
    q = b.math("ADD", b.math("MULTIPLY", n, 0.68), b.math("MULTIPLY", n2, 0.32))
    g = lambda c: tuple(x * k for x in c)
    col = b.ramp(q, [(0.30, g((0.028, 0.020, 0.017))), (0.44, g((0.074, 0.043, 0.029))), (0.56, g((0.128, 0.072, 0.043))), (0.70, g((0.200, 0.115, 0.066)))])
    hs = b.node("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.5; hs.inputs["Value"].default_value = 0.7 * k; b.link(T["col"], hs.inputs["Color"])
    col = b.mix(0.35, col, hs.outputs[0])
    st = b.node("ShaderNodeMapping"); st.inputs["Scale"].default_value = (12.0, 12.0, 1.0); b.link(v, st.inputs[0])
    col = b.mix(b.math("MULTIPLY", _mr(b, b.noise(st.outputs[0], 1.0, 6, 0.66), 0.5, 0.72), 0.5), col, g((0.040, 0.026, 0.019)))
    ge = b.node("ShaderNodeNewGeometry"); nz = b.node("ShaderNodeSeparateXYZ"); b.link(ge.outputs["Normal"], nz.inputs[0])
    du = b.math("MULTIPLY", _mr(b, nz.outputs[2], 0.4, 0.95), _mr(b, b.noise(v, 3.0, 6, 0.66), 0.38, 0.66))
    col = b.mix(b.math("MULTIPLY", du, dust), col, (0.165, 0.138, 0.105))
    b.set("Base Color", col); b.set("Roughness", 0.88); b.set("Metallic", 0.08)
    b.bump(b.math("ADD", n, T["h"]), 0.6, 0.005)
    return b.mat


def mat_rail_steel(name="ck_rail"):
    """Ray: gövde ve taban koyu kahve pas, mantarın üstü seyrek geçen tekerle parlamış donuk çelik."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    b = MB(name); v = common._obj_vec(b)
    n = b.noise(v, 14.0, 6, 0.7); lg = b.node("ShaderNodeMapping"); lg.inputs["Scale"].default_value = (0.8, 9.0, 9.0); b.link(v, lg.inputs[0])
    ln = b.noise(lg.outputs[0], 2.0, 6, 0.7)
    col = b.ramp(b.math("ADD", b.math("MULTIPLY", n, 0.55), b.math("MULTIPLY", ln, 0.45)), [(0.32, (0.022, 0.016, 0.013)), (0.48, (0.058, 0.035, 0.024)), (0.62, (0.105, 0.060, 0.037)), (0.75, (0.150, 0.088, 0.052))])
    ge = b.node("ShaderNodeNewGeometry"); sp = b.node("ShaderNodeSeparateXYZ"); b.link(ge.outputs["Normal"], sp.inputs[0]); ps = b.node("ShaderNodeSeparateXYZ"); b.link(v, ps.inputs[0])
    top = b.math("MULTIPLY", _mr(b, sp.outputs[2], 0.80, 0.96), _mr(b, ps.outputs[2], 0.225, 0.240))
    sh = b.math("MULTIPLY", top, _mr(b, ln, 0.34, 0.60))
    c2 = b.mix(sh, col, (0.225, 0.205, 0.190))
    # taban pabucunda birikmiş toz
    du = b.math("MULTIPLY", b.math("MULTIPLY", _mr(b, sp.outputs[2], 0.6, 0.95), b.math("SUBTRACT", 1.0, _mr(b, ps.outputs[2], 0.17, 0.2))), 0.6)
    c2 = b.mix(du, c2, (0.115, 0.092, 0.068))
    b.set("Base Color", c2); b.set("Metallic", b.math("MULTIPLY", sh, 0.75)); b.set("Roughness", b.math("SUBTRACT", 0.88, b.math("MULTIPLY", sh, 0.42)))
    b.bump(b.math("MULTIPLY", n, b.math("SUBTRACT", 1.0, b.math("MULTIPLY", sh, 0.8))), 0.5, 0.004)
    return b.mat


def sampler(Q):
    """Izgarada (u, v) -> nokta (Vector)."""
    n, k = Q.shape[:2]

    def fn(u, v):
        a, b = min(max(u, 0.0), 1.0) * (n - 1), min(max(v, 0.0), 1.0) * (k - 1); i, j = min(int(a), n - 2), min(int(b), k - 2); s_, t = a - i, b - j
        return Vector((Q[i, j] * (1 - s_) + Q[i + 1, j] * s_) * (1 - t) + (Q[i, j + 1] * (1 - s_) + Q[i + 1, j + 1] * s_) * t)
    return fn


def lay(name, P, pins, col, mat, seed=1, frames=60, grow=0.03, bend=0.5, **kw):
    """Bir yüzeyin üstüne serilen branda. pins: (u, v) noktaları; col: [(V, F)] çarpışma yüzeyleri."""
    n, k = P.shape[:2]; m = np.zeros((n, k), bool)
    for (u, v) in pins:
        i, j = int(round(u * (n - 1))), int(round(v * (k - 1))); m[max(0, i - 1):i + 2, max(0, j - 1):j + 2] = True
    Q = drape_sim(name, P, m, col, frames, bend=bend, grow=grow)
    return cloth_mesh(name, Q, mat, seed, **kw), Q


def surf(fn, n, k, u=(0.0, 1.0), v=(0.0, 1.0)):
    P = np.array([[tuple(fn(a, b)) for b in np.linspace(v[0], v[1], k)] for a in np.linspace(u[0], u[1], n)], float)
    return P


def col_grid(P):
    return (P.reshape(-1, 3), grid_faces(*P.shape[:2]))


# ------------------------------------------------------------------ paslanmış boya (camp ışığına göre: koyu kahve pas)
def mat_paint(name, color, wear=0.5, rk=0.62):
    """carkit.mat_paint'in üs hâli: pas turuncuya kaçmaz, boya güneşte solar, altından kahve akar."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    b = MB(name); v = common._obj_vec(b); n, ramp = carkit._layers(b, v, False)
    T = common._tex_layer(b, v, "rusty_metal_03", 0.8, (1, 1, 1), 0.2)
    hs = b.node("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.66; hs.inputs["Value"].default_value = rk; b.link(T["col"], hs.inputs["Color"])
    R_ = b.mix(1.0, hs.outputs[0], b.ramp(b.noise(v, 4.2, 6, 0.68), [(0.36, (0.42, 0.38, 0.36)), (0.52, (0.80, 0.74, 0.70)), (0.68, (1.12, 1.0, 0.92))])); R_.node.blend_type = "MULTIPLY"
    D = common._tex_layer(b, v, "dirt", 1.4, (0.46, 0.40, 0.33), 0.0)
    ge = b.node("ShaderNodeNewGeometry"); po = ramp(ge.outputs["Pointiness"], 0.515, 0.57)
    at = b.node("ShaderNodeAttribute", attribute_name="rusty")
    q = b.math("ADD", b.math("MULTIPLY", n(2.3, 7, 0.7), 0.62), b.math("MULTIPLY", n(19.0, 4), 0.38))
    q = b.math("ADD", q, b.math("ADD", b.math("MULTIPLY", at.outputs["Fac"], 0.30), b.math("MULTIPLY", po, 0.09)))
    mr = ramp(q, 0.70 - wear * 0.24, 0.735 - wear * 0.24); halo = ramp(q, 0.60 - wear * 0.24, 0.72 - wear * 0.24)
    fade = b.mix(b.math("MULTIPLY", n(1.1, 5), 0.8), color, tuple(c * 0.60 + 0.075 for c in color))
    up = b.node("ShaderNodeSeparateXYZ"); b.link(ge.outputs["Normal"], up.inputs[0])
    fade = b.mix(b.math("MULTIPLY", ramp(up.outputs["Z"], 0.5, 1.0), 0.45), fade, tuple(c * 0.45 + 0.14 for c in color))
    fade = b.mix(b.math("MULTIPLY", halo, 0.55), fade, (0.085, 0.048, 0.030))
    st = b.node("ShaderNodeMapping"); st.inputs["Scale"].default_value = (13.0, 13.0, 0.9); b.link(v, st.inputs[0])
    fade = b.mix(b.math("MULTIPLY", ramp(b.noise(st.outputs[0], 1.0, 6, 0.68), 0.50, 0.72), 0.68), fade, (0.070, 0.043, 0.029))
    col = b.mix(mr, fade, R_)
    col = b.mix(b.math("MULTIPLY", ramp(n(1.6, 5, 0.6), 0.42, 0.72), 0.5), col, D["col"])
    b.set("Base Color", col)
    rn = b.node("ShaderNodeMix", data_type="FLOAT"); b.link(mr, rn.inputs[0]); rn.inputs[2].default_value = 0.52; rn.inputs[3].default_value = 0.92
    b.set("Roughness", rn.outputs[0]); b.set("Metallic", 0.05)
    b.bump(b.math("ADD", b.math("MULTIPLY", b.math("MULTIPLY", T["h"], mr), 0.7), b.math("ADD", b.math("MULTIPLY", mr, -0.6), b.math("MULTIPLY", n(60.0, 2), 0.05))), 0.55, 0.006)
    return b.mat


# ------------------------------------------------------------------ taş ve toprak
_RK = []


def rock(rs, p, s_, coll=None):
    """Islak, çamurlu kırık taş."""
    if not _RK:
        ms = [SK.mat_stone("ck_rock%d" % i, c, False) for i, c in enumerate(((0.225, 0.195, 0.160), (0.150, 0.145, 0.138), (0.190, 0.155, 0.122)))]
        for k in range(18):
            r3 = np.random.RandomState(k + 140); h_ = (1.0, r3.uniform(0.55, 0.95), r3.uniform(0.35, 0.8))
            _RK.append(RB.poly_piece("ckrock", h_, [(r3.normal(size=3), r3.uniform(0.45, 0.85)) for _ in range(6)], 1900 + k, ms[k % 3], 3, 0.10, 0.03, (0, 0, 0), 70.0))
    o = bpy.data.objects.new("rock", rs.choice(_RK)); link(o, coll or props_coll)
    o.location = (p[0], -p[1], p[2]); o.rotation_euler = (rs.uniform(0, 6), rs.uniform(0, 6), rs.uniform(0, 6))
    o.scale = (s_ * rs.uniform(0.8, 1.3), s_ * rs.uniform(0.7, 1.0), s_ * rs.uniform(0.6, 0.9))
    return o


def earth_mound(x, y, rx, ry, h, mat, seed, z=0.0, coll=None, clods=170, tone=(0.150, 0.112, 0.082)):
    """Kürekle atılmış toprak tümseği: topaklar, kenara dökülen kırıntı."""
    U, A = np.meshgrid(np.linspace(0, 1, 60) ** 0.8, np.linspace(0, 2 * np.pi, 150), indexing="ij")
    w = 1 + 0.07 * np.sin(2 * A + seed) + 0.05 * np.sin(5 * A + seed * 2)
    X, Y = x + rx * U * w * np.cos(A), y + ry * U * w * np.sin(A)
    prof = np.clip(1 - U ** 2.1, 0, 1) ** 0.85
    cl = 1 - np.abs(2 * fbm(X, Y, 4.5, 4, seed) - 1); f2 = fbm(X, Y, 13.0, 4, seed + 1) - 0.5
    Z = z - 0.05 * U ** 8 + h * prof * (0.82 + 0.36 * fbm(X, Y, 1.7, 3, seed + 2)) + ((cl - 0.6) * 0.075 + f2 * 0.055) * np.clip(1.15 - U ** 6, 0, 1)
    i3 = np.arange(U.size).reshape(U.shape)
    o = raw_mesh("mound", np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([i3[:-1, :-1], i3[1:, :-1], i3[1:, 1:], i3[:-1, 1:]], -1).reshape(-1, 4), mat, coll, True)
    rs = np.random.RandomState(seed)
    t, a = np.sqrt(rs.uniform(0, 1.35, clods)), rs.uniform(0, 6.28, clods)
    cx, cy = x + rx * t * np.cos(a), y + ry * t * np.sin(a); cz = z + h * np.clip(1 - t ** 2.1, 0, 1) ** 0.85 * 0.95
    k = rs.uniform(0.7, 1.15, clods)[:, None]
    RB.crumbs("clods", cx, cy, cz, rs.choice([0.018, 0.026, 0.036, 0.055], clods, p=[0.4, 0.33, 0.2, 0.07]), np.array(tone)[None] * k, rs, coll)
    return o


def protect():
    """Ortak kalıplar adımlar arası temizlikte (kullanıcısı kalmayan ağlar silinir) yok olmasın."""
    for L in list(RB._P.values()) + [_RK, SK._ROCKS]:
        for me in (L if isinstance(L, (list, tuple)) else [L]):
            if isinstance(me, bpy.types.Mesh):
                me.use_fake_user = True


def pile(x, y, r, h, seed, z=0.0, squash=(1.0, 1.0), planks=4, rebar=3, wet=0.60, **kw):
    """Fizikle yığılmış moloz; üsteki çamurlu, ıslak tona çekilir."""
    objs = RB.heap(x, y, r, h, 7000 + seed, z, squash, planks, rebar, **kw)
    for o in objs:
        c = o.color; o.color = (c[0] * wet, c[1] * wet * 0.98, c[2] * wet * 0.95, 1)
    protect()
    return objs
