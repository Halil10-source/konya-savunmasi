"""Yıkıntı takımı: hücreli duvar (tuğla çekirdek + dökülen sıva), kırık döşeme, yükseklik haritalı zemin, araba ve
tramvay enkazı, tabela/duvar yazısı. Ölçüler metre, yerel sahne ekseni (x sağ, y izleyiciye, z yukarı).
street.py ve diğer sahneler kullanır."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Euler
from common import *

FONT_DIR = os.path.join(TEX_DIR, "fonts")
_FONTS = {}


# ------------------------------------------------------------------ gürültü
def _vnoise(x, y, seed):
    """Düzgün aradeğerli 2B değer gürültüsü (0..1)."""
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

    def h(a, b):
        n = (a * 374761393 + b * 668265263 + seed * 2147483647) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    a, b, c, d = h(xi, yi), h(xi + 1, yi), h(xi, yi + 1), h(xi + 1, yi + 1)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(x, y, scale=1.0, octv=4, seed=1, gain=0.5):
    x, y = np.asarray(x, float) * scale, np.asarray(y, float) * scale
    s, a, t = 0.0, 1.0, 0.0
    for k in range(octv):
        s = s + a * _vnoise(x * 2 ** k + 17.3 * k, y * 2 ** k - 9.1 * k, seed + k * 101)
        t += a
        a *= gain
    return s / t


# ------------------------------------------------------------------ örgü kurucular
def raw_mesh(name, verts, faces, mat, coll=None, smooth=False):
    """verts: yerel metre (x, y, z) dizisi; faces: dörtgen/üçgen listesi ya da Nx4 dizi."""
    v = np.asarray(verts, float).copy()
    v[:, 1] *= -1.0
    me = bpy.data.meshes.new(name)
    f = faces.tolist() if isinstance(faces, np.ndarray) else faces
    me.from_pydata(v.tolist(), [], f)
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(mat)
    o = new_obj(name, me, coll or props_coll)
    me.validate()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return o


def cells(name, u0, u1, v0, v1, du, dv, keep, thick, fn, mat, coll=None, jitter=0.35, seed=3, bulge=0.0, near=None, lip=0.05):
    """Hücreli levha: keep(U, V) -> bool; fn(u, v, w) -> (x, y, z), w=0 ön yüz, w=thick arka yüz.
    Kenarlar hücre köşelerinin oynatılmasıyla kırık durur."""
    nu, nv = max(1, int(round((u1 - u0) / du))), max(1, int(round((v1 - v0) / dv)))
    us, vs = np.linspace(u0, u1, nu + 1), np.linspace(v0, v1, nv + 1)
    U, V = np.meshgrid((us[:-1] + us[1:]) / 2, (vs[:-1] + vs[1:]) / 2, indexing="ij")
    K = np.asarray(keep(U, V), bool)
    if not K.any():
        return None
    rs = np.random.RandomState(seed)
    GU, GV = np.meshgrid(us, vs, indexing="ij")
    # oynatma yalnız kırık kenarda (tam komşulu köşeler düz kalır)
    pad = np.pad(K, 1, constant_values=True)
    full = pad[:-1, :-1] & pad[1:, :-1] & pad[:-1, 1:] & pad[1:, 1:]
    edge = ~full
    GU = GU + edge * rs.uniform(-jitter, jitter, GU.shape) * du
    GV = GV + edge * rs.uniform(-jitter, jitter, GV.shape) * dv
    wob = rs.uniform(-1, 1, GU.shape) * bulge * edge
    nr = np.clip(near(GU, GV), 0, 1) if near is not None else None        # deliğe yakınlık: sac kenarı bükülür, orada pas yoğundur
    if nr is not None:
        wob = wob + lip * nr ** 3 * (0.4 + 1.2 * fbm(GU, GV, 5.0, 3, seed + 77))
    X, Y, Z = fn(GU, GV, wob)
    A_ = np.stack([np.broadcast_to(a, GU.shape) for a in (X, Y, Z)], -1).reshape(-1, 3)
    X, Y, Z = fn(GU, GV, thick + wob * 0.5)
    B_ = np.stack([np.broadcast_to(a, GU.shape) for a in (X, Y, Z)], -1).reshape(-1, 3)
    N = A_.shape[0]
    idx = np.arange(N).reshape(GU.shape)
    i, j = np.nonzero(K)
    a, b, c, d = idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]
    F = [np.stack([a, b, c, d], -1), np.stack([a + N, d + N, c + N, b + N], -1)]
    P = np.pad(K, 1, constant_values=False)
    for (di, dj, p, q) in ((-1, 0, (0, 0), (0, 1)), (1, 0, (1, 0), (1, 1)), (0, -1, (0, 0), (1, 0)), (0, 1, (0, 1), (1, 1))):
        m_ = K & ~P[1 + di:1 + di + nu, 1 + dj:1 + dj + nv]
        i, j = np.nonzero(m_)
        s, e = idx[i + p[0], j + p[1]], idx[i + q[0], j + q[1]]
        F.append(np.stack([s, e, e + N, s + N], -1))
    F = np.concatenate(F)
    used = np.unique(F)
    remap = np.full(2 * N, -1); remap[used] = np.arange(len(used))
    o = raw_mesh(name, np.concatenate([A_, B_])[used], remap[F], mat, coll)
    if nr is not None and len(o.data.vertices) == len(used):
        o.data.attributes.new("rusty", "FLOAT", "POINT").data.foreach_set("value", np.concatenate([nr.reshape(-1)] * 2)[used].astype(np.float32))
    return o


def wall_x(y):
    """x boyunca uzanan, yüzü izleyiciye (+y) bakan duvar."""
    return lambda u, v, w: (u, y - w, v)


def wall_y(x):
    """y boyunca uzanan, yüzü +x'e bakan duvar."""
    return lambda u, v, w: (x - w, u, v)


def ruined_wall(name, u0, u1, z0, z1, fn, brick, plaster, holes=(), openings=(), seed=1, thick=0.28, top=None, peel=0.5,
                base_peel=0.6, cell=(0.12, 0.07), pcell=0.05, coll=None):
    """Tuğla duvar + üstünde yer yer dökülmüş sıva.
    openings: (ua, ub, za, zb) düzgün boşluklar; holes: (u, z, r) mermi/top delikleri; top(u)->z kırık üst kenar."""
    def solid(U, V, grow=0.0, n=0.0):
        K = np.ones(U.shape, bool)
        for (a, b, c, d) in openings:
            K &= ~((U > a - grow) & (U < b + grow) & (V > c - grow) & (V < d + grow))
        nz = fbm(U, V, 1.6, 4, seed) - 0.5
        for (hu, hz, r) in holes:
            K &= np.hypot(U - hu, V - hz) > r * (1.0 + 1.3 * nz) + n
        if top is not None:
            K &= V < top(U) + (fbm(U, V * 0.3, 2.4, 4, seed + 5) - 0.5) * 0.9 - n
        return K
    o = cells(name, u0, u1, z0, z1, cell[0], cell[1], lambda U, V: solid(U, V), thick, fn, brick, coll, 0.3, seed, 0.03)
    if plaster is not None:
        def pk(U, V):
            K = solid(U, V, 0.0, 0.16)
            q = fbm(U, V, 0.75, 5, seed + 9, 0.6)
            q = q + 0.22 * np.clip(1.0 - (V - z0) / 0.9, 0, 1) * base_peel
            for (hu, hz, r) in holes:
                q = q + 0.3 * np.clip(1.6 - np.hypot(U - hu, V - hz) / max(r, 0.1), 0, 1)
            return K & (q < 1.0 - peel * 0.9 + 0.02)
        f2 = lambda u, v, w: fn(u, v, w - 0.028)
        cells(name + "_siva", u0, u1, z0, z1, pcell, pcell, pk, 0.026, f2, plaster, coll, 0.45, seed + 2, 0.006)
    return o


def field(name, x0, x1, y0, y1, res, hfn, mat, coll=None, skirt=0.3):
    """Yükseklik haritalı zemin."""
    nx, ny = int((x1 - x0) / res) + 1, int((y1 - y0) / res) + 1
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing="ij")
    Z = hfn(X, Y)
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    idx = np.arange(nx * ny).reshape(nx, ny)
    f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    return raw_mesh(name, v, f, mat, coll or ground_coll, smooth=True)


def craters(X, Y, lst):
    """(x, y, r, derinlik): çukur + kabarık kenar."""
    Z = np.zeros(X.shape)
    for k, (cx, cy, r, d) in enumerate(lst):
        t = np.hypot(X - cx, Y - cy) / (r * (0.8 + 0.4 * fbm(X, Y, 1.3 / r + 0.4, 3, 40 + k)))
        Z += -d * np.clip(1 - t * t, 0, 1) ** 0.8 + d * 0.35 * np.exp(-((t - 1.12) / 0.2) ** 2)
    return Z


def plates(X, Y, n, seed, amp, x0, x1, y0, y1, mask=1.0):
    """Kırık plaka zemini: Voronoi hücreleri farklı yükseklik ve eğimde, araları çatlak."""
    rs = np.random.RandomState(seed)
    px, py = rs.uniform(x0, x1, n), rs.uniform(y0, y1, n)
    h, tx, ty = rs.uniform(-1, 1, n) * amp, rs.uniform(-1, 1, n) * amp * 0.9, rs.uniform(-1, 1, n) * amp * 0.9
    sh = X.shape
    xf, yf = X.ravel(), Y.ravel()
    wx, wy = xf + (fbm(xf, yf, 3.0, 3, seed) - 0.5) * 0.35, yf + (fbm(xf, yf, 3.0, 3, seed + 7) - 0.5) * 0.35
    out = np.zeros(len(xf))
    for s in range(0, len(xf), 40000):
        a = slice(s, s + 40000)
        D = np.hypot(wx[a, None] - px[None], wy[a, None] - py[None])
        i = np.argpartition(D, 1, axis=1)[:, :2]
        d = np.take_along_axis(D, i, 1)
        o = np.argsort(d, axis=1)
        i, d = np.take_along_axis(i, o, 1), np.take_along_axis(d, o, 1)
        k = i[:, 0]
        z = h[k] + tx[k] * (xf[a] - px[k]) + ty[k] * (yf[a] - py[k])
        z -= 0.05 * np.clip(1 - (d[:, 1] - d[:, 0]) / 0.05, 0, 1)
        out[a] = z
    return out.reshape(sh) * mask


def broken_slab(name, c, sx, sy, t, euler, mat, seed=1, rebar_mat=None, jag=0.25, coll=None, nre=10):
    """Kırık kenarlı beton döşeme parçası; kenarlarından inşaat demiri sarkar. c: (x, y, z) orta."""
    hx, hy = sx / 2, sy / 2

    def keep(U, V):
        e = np.minimum(np.minimum(U + hx, hx - U), np.minimum(V + hy, hy - V))
        return e > jag * (fbm(U, V, 1.4, 4, seed) * 2.0 - 0.55)
    cell = max(0.06, min(sx, sy) / 40)
    o = cells(name, -hx, hx, -hy, hy, cell, cell, keep, t, lambda u, v, w: (u, v, -w), mat, coll, 0.4, seed, 0.012)
    if o is None:
        return None
    o.location = (c[0], -c[1], c[2])
    o.rotation_euler = euler
    if rebar_mat is not None:
        rs = random.Random(seed)
        for k in range(nre):
            s = rs.choice((0, 1, 2, 3))
            a = rs.uniform(-0.8, 0.8)
            if s < 2:
                p, d = Vector(((hx - 0.25) * (1 if s else -1), a * hy, -t / 2)), Vector((1 if s else -1, rs.uniform(-0.25, 0.25), rs.uniform(-0.2, 0.35)))
            else:
                p, d = Vector((a * hx, (hy - 0.25) * (1 if s == 2 else -1), -t / 2)), Vector((rs.uniform(-0.25, 0.25), 1 if s == 2 else -1, rs.uniform(-0.2, 0.35)))
            L = rs.uniform(0.4, 1.1)
            q = [p, p + d * L * 0.5, p + d * L + Vector((rs.uniform(-0.2, 0.2), rs.uniform(-0.2, 0.2), rs.uniform(-0.4, 0.1)))]
            r_ = tube("rebar", q, 0.009, rebar_mat, coll, raw=True)
            r_.parent = o
    return o


def tube(name, pts, r, mat, coll=None, raw=False, res=2, cyclic=False, bez=True):
    """Kıvrık boru/kablo/demir. pts: yerel (x, y, z) metre; raw: Blender koordinatında Vector."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = res; cu.resolution_u = 6
    ps = [tuple(p) if raw else (p[0], -p[1], p[2]) for p in pts]
    if bez and len(ps) > 2:
        sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(ps) - 1)
        for bp, p in zip(sp.bezier_points, ps):
            bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
    else:
        sp = cu.splines.new("POLY"); sp.points.add(len(ps) - 1)
        for q, p in zip(sp.points, ps):
            q.co = (*p, 1.0)
    sp.use_cyclic_u = cyclic
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    return link(o, coll or props_coll)


def font(name):
    if name not in _FONTS:
        p = os.path.join(FONT_DIR, name)
        _FONTS[name] = bpy.data.fonts.load(p) if os.path.exists(p) else None
    return _FONTS[name]


def text(body, x, y, z, size, mat, fnt="Oswald.ttf", rot=0.0, extrude=0.0, squeeze=1.0, face="y", shear=0.0, bold=0.0):
    """Duvara/tabelaya yazı: orta alt nokta (x, y, z); face 'y' izleyiciye bakar, 'z' yere yazılır."""
    cu = bpy.data.curves.new("text", "FONT"); cu.body = body; cu.size = size; cu.align_x = "CENTER"
    f = font(fnt)
    if f:
        cu.font = f
    cu.extrude = extrude; cu.shear = shear; cu.offset = bold
    cu.materials.append(mat)
    o = link(bpy.data.objects.new("text", cu), props_coll)
    o.location = (x, -y, z)
    o.scale = (squeeze, 1, 1)
    o.rotation_euler = (math.pi / 2, 0, 0) if face == "y" else (0, 0, 0)
    if rot:
        o.rotation_euler = (Euler((0, -rot, 0)).to_matrix() @ Euler(o.rotation_euler).to_matrix()).to_euler() if face == "y" else (0, 0, rot)
    return o


def paint_mat(name, color, wear=0.5, scale=5.0):
    """Duvar yazısı/şablon boyası: yer yer silinmiş, akmış."""
    b = MB(name)
    v = b.node("ShaderNodeNewGeometry").outputs["Position"]
    n = b.math("ADD", b.math("MULTIPLY", b.noise(v, scale, 6, 0.7), 0.7), b.math("MULTIPLY", b.noise(v, scale * 7, 3, 0.6), 0.3))
    mr = b.node("ShaderNodeMapRange", i_From_Min=0.32 + wear * 0.15, i_From_Max=0.42 + wear * 0.15)
    b.link(n, mr.inputs[0])
    b.set("Base Color", b.mix(b.noise(v, scale * 1.7, 5, 0.65), color, tuple(c * 0.45 for c in color))); b.set("Roughness", 0.6)
    b.set("Alpha", b.math("MULTIPLY", mr.outputs[0], 0.92))
    return b.mat


def corrugated(name, w, h, mat, amp=0.018, pitch=0.076, bend=0.0, dent=0.05, seed=1, coll=None, tear=0.0):
    """Oluklu sac: yatay eksende dalga, isteğe bağlı bükülme, ezik ve yırtık kenar. Nesne ortası alt kenarda, xz düzleminde."""
    nx, nz = int(w / pitch * 6), max(4, int(h / 0.08))
    X, Z = np.meshgrid(np.linspace(-w / 2, w / 2, nx + 1), np.linspace(0, h, nz + 1), indexing="ij")
    Y = amp * np.sin(X / pitch * 2 * math.pi) + (fbm(X, Z, 1.2, 3, seed) - 0.5) * 2 * dent + bend * (Z / h) ** 2
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    idx = np.arange(v.shape[0]).reshape(X.shape)
    f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    if tear > 0:
        cx, cz = (X[:-1, :-1] + X[1:, 1:]) / 2, (Z[:-1, :-1] + Z[1:, 1:]) / 2
        e = np.minimum(np.minimum(cx + w / 2, w / 2 - cx), np.minimum(cz, h - cz))
        f = f[e > tear * (fbm(cx, cz, 3.0, 3, seed + 3) * 2 - 0.7)]
    o = raw_mesh(name, v, f.reshape(-1, 4), mat, coll, smooth=True)
    md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = 0.006
    return o


def put(o, x, y, z, rz=0.0, tilt=0.0, roll=0.0):
    """Nesneyi yerel metre konumuna koyar; rz Godot açısı, tilt x ekseni, roll y ekseni etrafında."""
    o.location = (x, -y, z)
    o.rotation_euler = (Matrix.Rotation(-rz, 3, "Z") @ Matrix.Rotation(tilt, 3, "X") @ Matrix.Rotation(roll, 3, "Y")).to_euler()
    return o


# ------------------------------------------------------------------ araba enkazı
def wreck_car(x, y, rot, mats, seed=1, van=False, z=0.0, lean=(0.0, 0.0), burnt=True, hood=True, door=True):
    """Yanmış/çürümüş araba kabuğu: kaporta kesitlerden örülür, çamurluk oyukları, boş cam çerçeveleri, koltuk iskeleti,
    açık kaput ve kapı. mats: body, dark, metal, tire, seat, glass."""
    rs = random.Random(seed)
    root = bpy.data.objects.new("car", None); link(root, props_coll)
    L, W, belt, roof = (4.6, 1.8, 1.08, 1.98) if van else (4.25, 1.7, 0.86, 1.36)
    h2 = L / 2
    parts_ = []
    # uzunlamasına profil: kaput/bagaj yüksekliği
    if van:
        px = [-h2, -h2 + 0.1, 1.3, 1.75, h2 - 0.08, h2]; pz = [1.0, belt, belt, 1.0, 0.86, 0.5]
    else:
        px = [-h2, -h2 + 0.12, -1.25, 0.75, 1.75, h2 - 0.08, h2]; pz = [0.55, 0.86, 0.9, 0.9, 0.82, 0.72, 0.42]
    pw = [(-h2, 0.86), (-h2 + 0.25, 0.97), (0.0, 1.0), (h2 - 0.4, 0.95), (h2, 0.78)]
    NX = 96
    xs = np.linspace(-h2, h2, NX + 1)
    topz = np.interp(xs, px, pz)
    hw = np.interp(xs, [p[0] for p in pw], [p[1] for p in pw]) * W / 2
    # kesit: alttan üste, yan panel
    sec_t = np.linspace(0, 1, 13)
    side_v, idx = [], None
    wheels = (-h2 + 0.78, h2 - 0.82)
    for s in (-1, 1):
        Xg = np.repeat(xs[:, None], 13, 1)
        zlow = 0.2
        Zg = zlow + (topz[:, None] - zlow) * sec_t[None]
        bul = 1.0 - 0.1 * (1 - sec_t[None]) ** 2 - 0.06 * sec_t[None] ** 4
        Yg = s * hw[:, None] * bul
        dn = (fbm(Xg, Zg, 1.4, 4, seed + (7 if s > 0 else 0)) - 0.5) * 0.09 + (fbm(Xg, Zg, 6, 2, seed) - 0.5) * 0.012
        Yg = Yg - s * np.abs(dn)
        # kapı derzleri
        for dx in ((-0.15, 0.95) if not van else (0.1, 1.2)):
            Yg = Yg - s * 0.018 * np.exp(-((Xg - dx) / 0.018) ** 2) * (Zg > 0.3)
        cx = (Xg[:-1, :-1] + Xg[1:, 1:]) / 2; cz = (Zg[:-1, :-1] + Zg[1:, 1:]) / 2
        K = np.ones(cx.shape, bool)
        for wx in wheels:
            K &= np.hypot(cx - wx, cz - 0.3) > 0.375
            r = np.hypot(Xg - wx, Zg - 0.3)
            snap = (np.abs(r - 0.375) < 0.05)
            Xg = np.where(snap, wx + (Xg - wx) / np.maximum(r, 1e-3) * 0.375, Xg)
            Zg = np.where(snap, 0.3 + (Zg - 0.3) / np.maximum(r, 1e-3) * 0.375, Zg)
        K &= fbm(cx, cz, 2.2, 4, seed + 31) + 0.35 * np.clip(cz - 0.2, 0, 0.35) / 0.35 > 0.34     # pasın yediği etek
        id_ = np.arange(Xg.size).reshape(Xg.shape)
        f = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1)[K]
        parts_.append(raw_mesh("car_side", np.stack([Xg, Yg, Zg], -1).reshape(-1, 3), f, mats["body"], None, True))
    # üst kapaklar: kaput ve bagaj (kabin aralığı boş)
    cab0, cab1 = (-h2 + 0.12, 1.35) if van else (-1.3, 0.85)

    def lid(xa, xb, nm, lift=0.0, sag=0.05):
        X, T = np.meshgrid(np.linspace(xa, xb, 24), np.linspace(-1, 1, 21), indexing="ij")
        hwx = np.interp(X, xs, hw) * 0.95
        Z = np.interp(X, xs, topz) + 0.045 * (1 - T ** 2) - (fbm(X, T, 1.6, 3, seed + 3) - 0.35) * sag * (1 - T ** 2)
        id_ = np.arange(X.size).reshape(X.shape)
        f = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4)
        v = np.stack([X, T * hwx, Z], -1).reshape(-1, 3)
        if lift:
            v = v - np.array([xa, 0, 0]); c, s_ = math.cos(lift), math.sin(lift)
            z0 = float(np.interp(xa, xs, topz)); dz = v[:, 2] - z0
            v = np.stack([xa + v[:, 0] * c - dz * s_, v[:, 1], z0 + v[:, 0] * s_ + dz * c], -1)
        o = raw_mesh(nm, v, f, mats["body"], None, True)
        md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = 0.02
        parts_.append(o)
    if not van:
        lid(-h2 + 0.02, cab0, "trunk", 0.0)
    if hood:
        lid(cab1, h2 - 0.03, "hood", rs.uniform(0.7, 1.0) if not van else 0.0)
        # motor bloğu
        parts_.append(raw_box((1.45 if not van else 1.95), 0, 0.42, 0.55, 0.6, 0.36, mats["metal"]))
        for k in range(4):
            parts_.append(raw_box((1.3 if not van else 1.8) + k * 0.1, 0.05, 0.78, 0.06, 0.34, 0.05, mats["dark"]))
    else:
        lid(cab1, h2 - 0.03, "hood")
    # ön/arka yüz, tamponlar, ızgara boşluğu, far yuvaları
    for s, xx in ((1, h2), (-1, -h2)):
        parts_.append(raw_box(xx - s * 0.03, 0, 0.3, 0.05, W * 0.76, 0.42 if s < 0 else 0.3, mats["dark"]))
        parts_.append(raw_box(xx + s * 0.05, 0, 0.3, 0.1, W * 0.94, 0.14, mats["metal"], rz=rs.uniform(-0.05, 0.05), bev=0.03))
        for q in (-1, 1):
            c = cyl_obj("lamp", xx + s * 0.01, q * W * 0.33, 0.62, 0.085, 0.05, mats["glass"], "x")
            parts_.append(c)
    # kabin: direkler ve tavan
    rw = W * 0.4
    if van:
        rx0, rx1, a_foot = -h2 + 0.2, 0.95, 1.4
    else:
        rx0, rx1, a_foot = -0.95, 0.25, 0.85
    for s in (-1, 1):
        by = s * W * 0.475
        parts_.append(tube("apil", [(a_foot, by, belt), (rx1 + 0.05, s * rw, roof - 0.03)], 0.028, mats["body"]))
        parts_.append(tube("cpil", [(cab0 - (0 if van else 0.05), by, belt), (rx0 - 0.03, s * rw, roof - 0.03)], 0.045, mats["body"]))
        for bx_ in ((-0.22,) if not van else (-1.2, -0.3, 0.35)):
            parts_.append(tube("bpil", [(bx_, by, belt), (bx_, s * rw, roof - 0.02)], 0.03, mats["body"]))
        parts_.append(tube("cant", [(rx1 + 0.05, s * rw, roof - 0.03), (rx0 - 0.03, s * rw, roof - 0.03)], 0.03, mats["body"]))
        if van:     # minibüsün alt pencere bandı
            parts_.append(raw_box(-0.45, s * W * 0.46, belt, 3.2, 0.03, 0.16, mats["body"]))
    X, T = np.meshgrid(np.linspace(rx0 - 0.05, rx1 + 0.08, 26), np.linspace(-1, 1, 17), indexing="ij")
    Z = roof + 0.05 * (1 - T ** 2) - np.clip(fbm(X, T, 1.1, 3, seed + 13) - 0.42, 0, 1) * (0.55 if burnt else 0.15) * (1 - T ** 2)
    id_ = np.arange(X.size).reshape(X.shape)
    o = raw_mesh("roof", np.stack([X, T * rw, Z], -1).reshape(-1, 3), np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4), mats["body"], None, True)
    md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = 0.025
    parts_.append(o)
    # iç: taban, gösterge, direksiyon, koltuk iskeletleri
    parts_.append(raw_box(0, 0, 0.22, L * 0.86, W * 0.84, 0.05, mats["dark"]))
    parts_.append(raw_box(a_foot - 0.18, 0, 0.55, 0.3, W * 0.84, 0.3, mats["dark"], bev=0.04))
    sw = cyl_obj("wheel_s", a_foot - 0.42, 0.36, 0.88, 0.18, 0.025, mats["dark"], "x"); parts_.append(sw)
    rows = (0.05, -0.85) if not van else (0.6, -0.3, -1.1, -1.8)
    for rx in rows:
        for s in (-1, 1):
            parts_.append(raw_box(rx, s * 0.38, 0.36, 0.45, 0.5, 0.1, mats["seat"], bev=0.04))
            parts_.append(raw_box(rx - 0.26, s * 0.38, 0.42, 0.1, 0.48, 0.55, mats["seat"], ry=0.2, bev=0.04))
    # açık kapı
    if door:
        s = 1
        d = raw_box(0.45, 0, 0, 0.98, 0.05, belt - 0.24, mats["body"], bev=0.02)
        d.location = (0, 0, 0)
        for v in d.data.vertices:
            v.co.x -= 0.94
        put(d, 0.93, s * W * 0.49, 0.24, rz=rs.uniform(0.5, 1.0))
        parts_.append(d)
    # tekerlekler: çoğu yanmış jant
    for wx in wheels:
        for s in (-1, 1):
            gone = rs.random() < (0.55 if burnt else 0.2)
            r = 0.21 if gone else 0.3
            t = cyl_obj("tyre", wx + rs.uniform(-0.02, 0.02), s * (W / 2 - 0.13), r, r, 0.19, mats["metal"] if gone else mats["tire"], "y", seg=26, bev=0.03)
            parts_.append(t)
            parts_.append(cyl_obj("hub", wx, s * (W / 2 - 0.035), r, r * 0.55, 0.05, mats["metal"], "y", seg=14, bev=0.01))
    # cam kırıkları
    for k in range(26):
        a = rs.uniform(-L / 2, L / 2); b_ = rs.choice((-1, 1)) * (W / 2 + rs.uniform(0.05, 0.5))
        parts_.append(raw_box(a, b_, 0.012, rs.uniform(0.02, 0.06), rs.uniform(0.02, 0.05), 0.004, mats["glass"], rz=rs.uniform(0, 3)))
    for o in parts_:
        o.parent = root
    root.location = (x, -y, z - (0.07 if burnt else 0.0))
    root.rotation_euler = (lean[0], lean[1], -rot)
    return root


def raw_box(cx, cy, z0, sx, sy, sz, mat, rz=0.0, ry=0.0, bev=0.0, coll=None):
    """Yerel metre kutu (ortası cx, cy; tabanı z0); köşeleri nesne koordinatında."""
    X, Y, Z = sx / 2, sy / 2, sz
    v = [(-X, -Y, 0), (X, -Y, 0), (X, Y, 0), (-X, Y, 0), (-X, -Y, Z), (X, -Y, Z), (X, Y, Z), (-X, Y, Z)]
    o = raw_mesh("rbox", v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, coll)
    o.location = (cx, -cy, z0)
    o.rotation_euler = (0, ry, -rz)
    if bev:
        md = o.modifiers.new("b", "BEVEL"); md.width = bev; md.segments = 2
    return o


def light_bulb(MAT, cx, cy, cz):
    """Kablodan sarkan ampul: koyu duy, armut biçimli sıcak cam (haritadaki 0.24 rötuşuyla aynı biçim)."""
    cyl_obj("bulb_socket", cx, cy, cz + 0.045, 0.016, 0.045, MAT["iron"] if "iron" in MAT else MAT["bulb"])
    cyl_obj("bulb_neck", cx, cy, cz + 0.012, 0.027, 0.026, MAT["bulb"], r2=0.015)
    me = bpy.data.meshes.new("bulb"); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=9, radius=0.03)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me); bm.free(); me.materials.append(MAT["bulb"])
    o = new_obj("bulb", me, props_coll); o.location = (cx, -cy, cz - 0.012)
    return o


def cyl_obj(name, cx, cy, cz, r, h, mat, axis="z", seg=18, bev=0.0, coll=None, r2=None):
    """Eksenli silindir (ortası cx, cy, cz)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    for f in bm.faces:
        f.smooth = len(f.verts) == 4
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    o = new_obj(name, me, coll or props_coll)
    o.location = (cx, -cy, cz)
    o.rotation_euler = {"z": (0, 0, 0), "x": (0, math.pi / 2, 0), "y": (math.pi / 2, 0, 0)}[axis]
    if bev:
        md = o.modifiers.new("b", "BEVEL"); md.width = bev; md.segments = 2; md.limit_method = "ANGLE"
    return o


# ------------------------------------------------------------------ nostaljik tramvay enkazı
def wreck_tram(x, y, rot, mats, seed=5, lean=0.09, z=0.0):
    """Raydan çıkmış iki dingilli nostaljik tramvay: kırmızı alt gövde, krem pencere bandı, eğri tavan, tahta banklar."""
    rs = random.Random(seed)
    root = bpy.data.objects.new("tram", None); link(root, props_coll)
    L, W = 8.4, 2.15
    zf, zb, zt, zr = 0.62, 1.42, 2.55, 2.75      # taban, bel, pencere üstü, tavan başlangıcı
    ps = []
    nwin = 7
    bay = (L - 2.4) / nwin
    ops = [(-L / 2 + 1.2 + k * bay + 0.07, -L / 2 + 1.2 + (k + 1) * bay - 0.07, zb + 0.05, zt - 0.08) for k in range(nwin)]
    doors = [(-L / 2 + 0.12, -L / 2 + 1.05, zf, zt - 0.05), (L / 2 - 1.05, L / 2 - 0.12, zf, zt - 0.05)]
    for s in (-1, 1):
        fn = (lambda u, v, w: (u, W / 2 - w, v)) if s > 0 else (lambda u, v, w: (u, -W / 2 + w, v))

        def keep(U, V, lo, hi, op):
            K = np.ones(U.shape, bool)
            for (a, b, c, d) in op:
                K &= ~((U > a) & (U < b) & (V > c) & (V < d))
            return K & (fbm(U, V, 1.5, 5, seed + s * 3 + 11, 0.6) > 0.3)
        nk = lambda U, V: np.exp(-np.clip(fbm(U, V, 1.5, 5, seed + s * 3 + 11, 0.6) - 0.3, 0, 1) / 0.022)
        ps.append(cells("tram_low", -L / 2, L / 2, zf - 0.12, zb, 0.016, 0.016, lambda U, V: keep(U, V, 0, 0, doors), 0.03, fn, mats["red"], None, 0.3, seed, near=nk, lip=0.045))
        ps.append(cells("tram_up", -L / 2, L / 2, zb, zr, 0.016, 0.016, lambda U, V: keep(U, V, 0, 0, ops + doors), 0.045, fn, mats["cream"], None, 0.2, seed + 1, near=nk, lip=0.02))
        yy = s * (W / 2 + 0.012)
        for zz, h in ((zb - 0.03, 0.05), (zt, 0.04), (zf + 0.02, 0.05)):
            ps.append(raw_box(0, yy, zz, L - (2.2 if zz < zt else 0), 0.03, h, mats["brass"]))
        if s > 0:
            t = text("47", 0.0, yy + 0.02, zf + 0.25, 0.42, mats["paint"]); ps.append(t)
    # uçlar: yuvarlatılmış ön yüzler
    for e in (-1, 1):
        def endfn(u, v, w, e=e):
            a = u / (W / 2)
            return (e * (L / 2 + 0.32 * (1 - a * a) - w), u * 1.0, v)
        wops = [(-0.95, -0.4, zb + 0.05, zt - 0.08), (-0.33, 0.33, zb + 0.05, zt - 0.08), (0.4, 0.95, zb + 0.05, zt - 0.08)]

        def ek(U, V, op):
            K = np.ones(U.shape, bool)
            for (a, b, c, d) in op:
                K &= ~((U > a) & (U < b) & (V > c) & (V < d))
            return K
        ps.append(cells("tram_endl", -W / 2, W / 2, zf - 0.12, zb, 0.03, 0.03, lambda U, V: ek(U, V, ()), 0.04, endfn, mats["red"], None, 0.2, seed + 3))
        ps.append(cells("tram_endu", -W / 2, W / 2, zb, zr, 0.02, 0.02, lambda U, V: ek(U, V, wops), 0.04, endfn, mats["cream"], None, 0.2, seed + 4))
        ps.append(cyl_obj("lamp", e * (L / 2 + 0.36), 0, 1.1, 0.13, 0.1, mats["glass"], "x"))
        ps.append(raw_box(e * (L / 2 + 0.4), 0, 0.38, 0.12, W * 0.8, 0.2, mats["dark"], bev=0.03))
    # tavan: kavisli, delik deşik; aydınlık bandı
    def rf(u, v, w):
        a = v / (W / 2 + 0.12)
        return (u, v, zr + 0.34 * (1 - a * a) - w)
    ps.append(cells("tram_roof", -L / 2 - 0.35, L / 2 + 0.35, -W / 2 - 0.12, W / 2 + 0.12, 0.018, 0.018,
                    lambda U, V: fbm(U, V, 0.9, 5, seed + 21, 0.6) > 0.36, 0.03, rf, mats["roof"], None, 0.3, seed + 5, near=lambda U, V: np.exp(-np.clip(fbm(U, V, 0.9, 5, seed + 21, 0.6) - 0.36, 0, 1) / 0.020), lip=0.07))
    ps.append(raw_box(0, 0, zr + 0.28, L * 0.6, 0.9, 0.22, mats["roof"], bev=0.05))
    ps.append(tube("trolley", [(0.4, 0, zr + 0.5), (-1.6, 0.25, zr + 0.95), (-3.6, 0.9, zr + 0.7)], 0.03, mats["dark"]))
    # taban, dingil, tekerlek, basamak
    ps.append(raw_box(0, 0, zf - 0.12, L, W - 0.1, 0.1, mats["dark"]))
    for wx in (-1.35, 1.35):
        for s in (-1, 1):
            # ray tekeri: bandaj, iç yanda flanş, içe çökük gövde, göbek ve paslı fren pabucu
            wm = mats.get("wheel", mats["dark"])
            ps.append(cyl_obj("wh", wx, s * 0.72, 0.34, 0.34, 0.085, wm, "y", seg=40, bev=0.012))
            ps.append(cyl_obj("whf", wx, s * 0.665, 0.34, 0.375, 0.022, wm, "y", seg=40, bev=0.006))
            ps.append(cyl_obj("whr", wx, s * 0.768, 0.34, 0.265, 0.016, mats.get("black", wm), "y", seg=32))
            ps.append(cyl_obj("whh", wx, s * 0.785, 0.34, 0.085, 0.05, wm, "y", seg=20, bev=0.01))
            ps.append(raw_box(wx + 0.40, s * 0.72, 0.20, 0.07, 0.09, 0.26, wm, bev=0.012))
        ps.append(raw_box(wx, 0, 0.3, 0.14, 1.5, 0.12, mats["dark"]))
    ps.append(raw_box(0, 0, 0.36, 3.6, 1.7, 0.16, mats["dark"]))
    for e in (-1, 1):
        for s in (-1, 1):
            ps.append(raw_box(e * (L / 2 - 0.6), s * (W / 2 + 0.08), 0.33, 0.8, 0.26, 0.05, mats["wood"]))
    # içeride tahta banklar ve tutunma direkleri
    for k in range(6):
        bx_ = -2.6 + k * 1.02
        for s in (-1, 1):
            if rs.random() < 0.8:
                ps.append(raw_box(bx_, s * 0.62, zf + 0.38, 0.42, 0.75, 0.05, mats["wood"]))
                ps.append(raw_box(bx_ - 0.2, s * 0.62, zf + 0.4, 0.05, 0.75, 0.5, mats["wood"], ry=-0.12))
        ps.append(tube("pole", [(bx_, 0.2, zf), (bx_, 0.2, zr + 0.2)], 0.016, mats["brass"]))
    for o in ps:
        if o is not None:
            o.parent = root
    root.location = (x, -y, z)
    root.rotation_euler = (lean, 0, -rot)
    return root


def hedgehog(x, y, z, mat, s=1.0, seed=0):
    """Tank engeli: üç çelik köşebent."""
    rs = random.Random(seed)
    root = bpy.data.objects.new("hedgehog", None); link(root, props_coll)
    for e in ((0.0, 0.95, 0.0), (0.95, 0.0, 1.57), (0.62, 0.62, 0.785)):
        for off, (a, b) in (((0, 0), (0.12, 0.014)), ((0.053, 0.053), (0.014, 0.12))):
            o = raw_box(off[0], off[1], -0.75 * s, a * s, b * s, 1.5 * s, mat)
            R = Euler(e).to_matrix().to_4x4()
            o.matrix_world = R @ Matrix.Translation((off[0], -off[1], -0.75 * s))
            o.parent = root
    root.location = (x, -y, z + 0.52 * s)
    root.rotation_euler = (rs.uniform(-0.15, 0.15), rs.uniform(-0.15, 0.15), rs.uniform(0, 6))
    return root


def razor_wire(pts, r, mat, seed=1, pitch=0.16):
    """Concertina tel: pts boyunca sarmal, dikenli."""
    P = [Vector((p[0], -p[1], p[2])) for p in pts]
    L = [0.0]
    for a, b in zip(P[:-1], P[1:]):
        L.append(L[-1] + (b - a).length)
    S = 30                                            # tur başına parça: halka düzgün yay çizer
    n = int(L[-1] / pitch * S)
    rs = np.random.RandomState(seed)
    nt = n // S + 3
    kn = lambda lo, hi: np.interp(np.arange(n + 1) / S, np.arange(nt), rs.uniform(lo, hi, nt))      # turdan tura yavaş değişir
    kr, kh, kt, kp = kn(0.88, 1.10), kn(0.86, 1.04), kn(-0.35, 0.35), kn(-0.05, 0.05)
    out = []
    for k in range(n + 1):
        d = L[-1] * k / n
        i = max(0, min(len(P) - 2, next((j for j in range(len(L) - 1) if L[j + 1] >= d), len(P) - 2)))
        t = (d - L[i]) / max(L[i + 1] - L[i], 1e-4)
        c = P[i].lerp(P[i + 1], t)
        dr = (P[i + 1] - P[i]).normalized()
        side = dr.cross(Vector((0, 0, 1))).normalized()
        a = 2 * math.pi * k / S
        # turlar sırayla kelepçelidir: ardışık halkalar üstte açılır, altta birleşir
        lean = 0.42 * pitch * math.sin(a * 0.5) + kt[k] * r * 0.5 * math.sin(a) + kp[k]
        out.append(c + side * math.cos(a) * r * kr[k] + Vector((0, 0, 1)) * (math.sin(a) * r * kr[k] * kh[k] + r) + dr * lean)
    o = tube("razor", out, 0.0055, mat, raw=True, res=1, bez=False)
    V, F = [], []                                     # jiletler: tele iki yandan geçen kısa bıçaklar
    A = np.array([tuple(q) for q in out]); T = np.diff(A, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-6)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]
    for q in np.arange(0.02, seg[-1], 0.055):
        k = min(len(T) - 1, int(np.searchsorted(seg, q)) - 1); c = A[k] + T[k] * (q - seg[k]); w = np.cross(T[k], rs.normal(size=3)); w /= max(np.linalg.norm(w), 1e-6)
        m = len(V); V += [tuple(c - T[k] * 0.017 + w * 0.015), tuple(c - T[k] * 0.004), tuple(c - T[k] * 0.017 - w * 0.015), tuple(c + T[k] * 0.017 - w * 0.015), tuple(c + T[k] * 0.004), tuple(c + T[k] * 0.017 + w * 0.015)]
        F += [(m, m + 1, m + 2), (m + 3, m + 4, m + 5), (m, m + 2, m + 3), (m, m + 3, m + 5)]
    raw_mesh("razor_blade", [(x, -y, z) for x, y, z in V], F, mat)
    return o


def _shroud_mat(mat, seed):
    """Kefen bezi: aynı kumaş, yere değen yerde çamur, başta ve gövdede sızıp kurumuş kan."""
    m = mat.copy(); m.name = "%s_kefen%d" % (mat.name, seed)
    nt = m.node_tree; N, K = nt.nodes, nt.links
    pr = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    rs = random.Random(seed * 13 + 5)
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); K.new(tc.outputs["Object"], sep.inputs[0])

    def math_(op, a, b=0.0, c=None, clamp=False):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for q, v in zip(n.inputs, (a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                q.default_value = v
            else:
                K.new(v, q)
        return n.outputs[0]

    def noise(sc, det=5.0, off=0.0):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (off, off * 0.7, 0); K.new(tc.outputs["Object"], mp.inputs[0])
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = sc; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = 0.62
        K.new(mp.outputs[0], n.inputs["Vector"])
        return n.outputs[0]

    src = pr.inputs["Base Color"].links[0].from_socket if pr.inputs["Base Color"].links else None

    def over(f, col):
        nonlocal src
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        K.new(f, mx.inputs[0])
        if src:
            K.new(src, mx.inputs[6])
        else:
            mx.inputs[6].default_value = pr.inputs["Base Color"].default_value
        mx.inputs[7].default_value = (*col, 1)
        src = mx.outputs[2]
    if src:      # yıkanmamış bez: mavi beyaz değil, sararmış ve isli
        mu = N.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1.0
        K.new(src, mu.inputs[6]); mu.inputs[7].default_value = (0.66, 0.55, 0.40, 1); src = mu.outputs[2]
    # rutubet ve kir halkaları
    over(math_("MULTIPLY", math_("SUBTRACT", noise(5.0, 6.0, seed * 1.7), 0.47, None, True), 4.2, None, True), (0.105, 0.080, 0.052))
    # çamur: alt kenar
    low = math_("SUBTRACT", 1.0, math_("DIVIDE", sep.outputs[2], 0.13), None, True)
    over(math_("MULTIPLY", math_("ADD", low, math_("SUBTRACT", noise(16.0), 0.55)), 1.25, None, True), (0.050, 0.038, 0.027))
    # kan: baş, göğüs ya da karın; kenarı koyu, içi kahverengi kırmızı
    for (cx, r) in ((rs.uniform(-0.86, -0.72), rs.uniform(0.13, 0.20)), (rs.uniform(-0.42, 0.05), rs.uniform(0.12, 0.24)), (rs.uniform(0.2, 0.5), rs.uniform(0.0, 0.12))):
        if r < 0.05:
            continue
        dx = math_("SUBTRACT", sep.outputs[0], cx); dy = math_("SUBTRACT", sep.outputs[1], rs.uniform(-0.09, 0.09))
        d = math_("SQRT", math_("ADD", math_("MULTIPLY", dx, dx), math_("MULTIPLY", dy, dy)))
        d = math_("ADD", d, math_("MULTIPLY", math_("SUBTRACT", noise(7.0, 6.0, cx * 9), 0.5), 0.42))
        over(math_("MULTIPLY", math_("SUBTRACT", r, d, None, True), 14.0, None, True), (0.080, 0.017, 0.010))
        over(math_("MULTIPLY", math_("SUBTRACT", r * 0.62, d, None, True), 12.0, None, True), (0.030, 0.005, 0.004))
    K.new(src, pr.inputs["Base Color"])
    return m


_KEF = {}


def shroud(x, y, rot, mat, seed=1, L=1.75):
    """Beze sarılıp iple bağlanmış ceset: baş, omuz, kalça, diz ve ayak ucu kumaşın altından belli olur."""
    nx, nt_ = 190, 96
    X, T = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, nt_), indexing="ij")
    kx = [0, 0.012, 0.05, 0.10, 0.145, 0.19, 0.26, 0.36, 0.46, 0.54, 0.64, 0.74, 0.84, 0.90, 0.95, 0.985, 1.0]
    kw = [0.012, 0.060, 0.098, 0.100, 0.082, 0.165, 0.225, 0.205, 0.180, 0.192, 0.170, 0.140, 0.118, 0.098, 0.094, 0.070, 0.012]     # yarım genişlik
    kh = [0.012, 0.090, 0.180, 0.195, 0.120, 0.165, 0.225, 0.215, 0.178, 0.182, 0.165, 0.172, 0.120, 0.105, 0.190, 0.160, 0.012]     # yükseklik
    fine = np.linspace(0, 1, 400)
    sm = lambda v: np.convolve(np.pad(np.interp(fine, kx, v), 9, mode="edge"), np.hanning(19) / np.hanning(19).sum(), "valid")
    w, h = np.interp(X, fine, sm(kw)), np.interp(X, fine, sm(kh))
    rs = np.random.default_rng(seed * 7 + 1)
    a = np.pi * T
    ropes = [0.147, 0.40 + rs.uniform(-0.03, 0.03), 0.665 + rs.uniform(-0.03, 0.03), 0.885]
    # bağ yerlerinde büzgü, aralarda uzun kıvrımlar, tepede üst üste binen bez kenarı
    n = np.zeros_like(X)
    for q in ropes:
        g = np.exp(-np.abs(X - q) / 0.045)
        n -= 0.020 * np.exp(-((X - q) / 0.014) ** 2)
        n += 0.013 * g * np.sin(a * 13 + 3.0 * fbm(X * 5, T * 6, 1.0, 2, seed + 3) * 3 + q * 40) * np.clip(np.abs(X - q) / 0.012, 0, 1)
    rid = 1 - np.abs(2 * fbm(X * 7 + 2.6 * T, T * 9 - 2.0 * X, 1.0, 3, seed) - 1)
    n += (rid - 0.72) * 0.030
    rid2 = 1 - np.abs(2 * fbm(X * 17 - 5.0 * T, T * 14 + 7.0 * X, 1.0, 3, seed + 9) - 1)
    n += (rid2 - 0.72) * 0.009
    hem = 0.56 + 0.07 * np.sin(X * 5 + seed) + 0.02 * np.sin(X * 23 + seed)
    n += 0.014 * (1 / (1 + np.exp((T - hem) * 90))) * np.clip(np.minimum(X, 1 - X) * 20, 0, 1)
    n *= np.clip(np.minimum(X, 1 - X) * 30, 0, 1)
    Y = np.cos(a) * (w + n) * (1.0 + 0.10 * np.clip(1 - np.sin(a) * 2.2, 0, 1))      # yerde bez hafif yayılır
    Z = np.clip(np.sin(a), 0, 1) ** 0.72 * (h + n)
    sway = 0.022 * np.sin(X * 4.2 + seed * 1.3)
    id_ = np.arange(X.size).reshape(X.shape)
    f = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4)
    key = (mat.name, seed)
    if key not in _KEF:
        _KEF[key] = _shroud_mat(mat, seed)
    o = raw_mesh("shroud", np.stack([(X - 0.5) * L, Y + sway, Z], -1).reshape(-1, 3), f, _KEF[key], None, True)
    ip = bpy.data.materials.get("kefen_ip")
    if ip is None:
        ip = bpy.data.materials.new("kefen_ip"); ip.use_nodes = True
        b = next(q for q in ip.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (0.16, 0.115, 0.065, 1); b.inputs["Roughness"].default_value = 0.95
    for q in ropes:
        i = int(round(q * (nx - 1)))
        for dq in (-1, 1):
            k = min(nx - 1, max(0, i + dq))
            pts = [((X[k, t] - 0.5) * L, (Y[k, t] + sway[k, t]) * 1.012, Z[k, t] * 1.012 + 0.004) for t in range(0, nt_, 5)]
            r = tube("rope", pts, 0.0075, ip); r.parent = o
        t0 = int(nt_ * 0.42)      # düğüm ve sarkan uç
        c = ((X[i, t0] - 0.5) * L, Y[i, t0] + sway[i, t0], Z[i, t0] + 0.012)
        r = tube("rope", [(c[0] - 0.02, c[1] - 0.015, c[2]), (c[0] + 0.012, c[1] + 0.012, c[2] + 0.012), (c[0] + 0.05, c[1] + 0.05, c[2] + 0.004), (c[0] + 0.07, c[1] + 0.10, c[2] - 0.012)], 0.007, ip); r.parent = o
    return put(o, x, y, 0.0, rot)


def sandbag_wall(x, y, z, length, layers, rz, mats, seed=1, coll=None, sag=0.0):
    """Üst üste sarkmış, ezik kum torbaları. (x, y): orta."""
    rs = random.Random(seed)
    n = max(1, int(round(length / 0.52)))
    out = []
    for l in range(layers):
        cnt = n - (l % 2)
        for k in range(cnt):
            t = (k + 0.5 + 0.5 * (l % 2)) / n - 0.5
            if l == layers - 1 and rs.random() < 0.12:
                continue
            px, py = x + math.cos(rz) * t * length, y + math.sin(rz) * t * length
            out.append(sandbag(px + rs.uniform(-0.02, 0.02), py + rs.uniform(-0.03, 0.03), z + l * 0.155 - sag * abs(t), rz + rs.uniform(-0.12, 0.12), mats, rs, coll))
    return out


_BAGS = []


def sandbag(x, y, z, rz, mats, rs, coll=None):
    """Tek torba: 6 farklı kalıptan biri (yarı dolu, buruşuk, dikişli uç)."""
    if not _BAGS:
        for k in range(6):
            U, T = np.meshgrid(np.linspace(-1, 1, 30), np.linspace(0, 1, 25), indexing="ij")
            a = 2 * np.pi * T
            prof = np.clip(1 - np.abs(U) ** 5, 0, 1) ** 0.5
            w = 0.17 * (0.62 + 0.38 * prof); h = 0.088 * prof + 0.012
            ca, sa = np.cos(a), np.sin(a)
            sq = (np.abs(ca) ** 3 + np.abs(sa) ** 3) ** (-1 / 3)
            nz = (fbm(U * 2.0 + k * 7, np.cos(a) + 3 + np.sin(a), 1.6, 4, 60 + k) - 0.5)
            Y = ca * sq * w * (1 + nz * 0.22); Z = h + sa * sq * h * (1 + nz * 0.35) - 0.012 * (1 - U ** 2) * (sa > 0)
            X = U * 0.29 * (1 + 0.03 * nz)
            id_ = np.arange(X.size).reshape(X.shape)
            f = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4)
            o = raw_mesh("bagproto", np.stack([X, Y, Z], -1).reshape(-1, 3), f, mats[0], props_coll, True)
            _BAGS.append(o.data)
            bpy.data.objects.remove(o)
    me = rs.choice(_BAGS)
    o = bpy.data.objects.new("sandbag", me)
    link(o, coll or props_coll)
    o.material_slots[0].link = "OBJECT"
    o.material_slots[0].material = rs.choice(mats)
    s = rs.uniform(0.94, 1.08)
    o.location = (x, -y, z)
    o.scale = (s, s * rs.uniform(0.94, 1.06), s * rs.uniform(0.9, 1.1))
    o.rotation_euler = (rs.uniform(-0.05, 0.05), rs.uniform(-0.05, 0.05), -rz + (math.pi if rs.random() < 0.5 else 0))
    return o


def sandbag_ring(x, y, z, r, a0, a1, layers, mats, seed=1, coll=None):
    rs = random.Random(seed)
    for l in range(layers):
        rr = r - l * 0.03
        n = max(2, int(round(math.radians(a1 - a0) * rr / 0.52)))
        for k in range(n + (0 if l % 2 == 0 else -1)):
            t = (k + (0.5 if l % 2 else 0.0) + 0.5) / n
            a = math.radians(a0 + (a1 - a0) * t)
            sandbag(x + math.cos(a) * rr, y + math.sin(a) * rr, z + l * 0.155, a + math.pi / 2 + rs.uniform(-0.1, 0.1), mats, rs, coll)


def tarp(name, pts4, mat, sag=0.15, seed=1, n=84, tatter=0.12, coll=None):
    """Dört köşeden gerili, sarkık, yırtık kenarlı branda. pts4: (x, y, z) köşeler sırayla."""
    U, V = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, n + 1), indexing="ij")
    p = [np.array(q, float) for q in pts4]
    P = (1 - U)[..., None] * (1 - V)[..., None] * p[0] + U[..., None] * (1 - V)[..., None] * p[1] + U[..., None] * V[..., None] * p[2] + (1 - U)[..., None] * V[..., None] * p[3]
    P[..., 2] -= sag * (4 * U * (1 - U)) ** 0.8 * (4 * V * (1 - V)) ** 0.8 + (fbm(U * 5, V * 5, 1.2, 4, seed) - 0.5) * 0.09
    P[..., 0] += (fbm(U * 4, V * 4, 1.5, 3, seed + 4) - 0.5) * 0.06
    id_ = np.arange(U.size).reshape(U.shape)
    f = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1)
    cu, cv = (U[:-1, :-1] + U[1:, 1:]) / 2, (V[:-1, :-1] + V[1:, 1:]) / 2
    e = np.minimum(np.minimum(cu, 1 - cu), np.minimum(cv, 1 - cv))
    f = f[e > tatter * (fbm(cu * 6, cv * 6, 1.8, 5, seed + 8, 0.6) * 2 - 0.9)]
    o = raw_mesh(name, P.reshape(-1, 3), f.reshape(-1, 4), mat, coll, True)
    md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = 0.008
    return o
