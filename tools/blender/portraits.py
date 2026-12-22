"""Ekip ekranı portreleri: kişi başına bir yakın baş-omuz fotoğrafı (assets/ui/portraits/<gövde>.png, 256x256).
Oyundaki sprite'ın aynı kıyafeti; ama yüz hattı, saç, sakal ve başlık yakın çekime göre ayrıca kurulur: gerçek saç
telleri (Cycles eğrileri), örgü bere, çizik miğfer, kasket, gömlek yakası, göz küreleri, deri altı ışık.
Göz hizasının biraz altından, dörtte üç önden; yandan sert sıcak ışık, arkadan soğuk kenar ışığı, dumanlı karanlık fon.
  build_humans.py --portraits --out OUT [--only hero,survivor1]  ->  OUT/raw/portraits/<gövde>.png"""
import math, os
from mathutils.bvhtree import BVHTree

PORTR = 256
KARE = 0.40        # karenin gerçek boyu (m)
PORTRAITS = {"hero": "hero", "survivor1": "survivor1_rifle", "survivor2": "survivor2_rifle", "survivor3": "survivor3_rifle", "civilian": "civilian_rifle"}

_H = "head/head-%s.target.gz"; _E = "expression/units/caucasian/%s.target.gz"
_frown = [(_E % "eyebrows-left-down", 0.5), (_E % "eyebrows-right-down", 0.5), (_E % "eye-left-slit", 0.35), (_E % "eye-right-slit", 0.35), (_E % "mouth-compression", 0.35)]
# yüz: MakeHuman hedefleri; hair (renk, uzunluk m, dalga), beard (renk, uzunluk m, sıklık), hat (tür, renk)
FACE = {
    "hero": dict(extra=[(_H % "head-square".replace("head-", ""), 0.8), (_H % "scale-horiz-incr", 0.2), (_E % "nose-depression", 0.35)] + _frown, race={"caucasian": 0.86, "african": 0.14}, age=0.56,
                 hair=((0.040, 0.030, 0.022), 0.030, 0.2), beard=((0.045, 0.034, 0.025), 0.009, 1.0), grey=0.10, hat=("helmet", (0.13, 0.145, 0.085)), yaw=0, cuts=((0.030, -0.018, 0.052, -0.044, 0.0011), (0.036, -0.016, 0.055, -0.034, 0.0008))),
    "survivor1": dict(extra=[(_H % "oval", 0.7), (_H % "fat-decr", 0.6)] + _frown[:2], age=0.42, hair=((0.060, 0.040, 0.026), 0.060, 0.6), beard=((0.070, 0.045, 0.028), 0.014, 1.0), grey=0.0,
                      hat=("beanie", (0.12, 0.105, 0.085)), yaw=8, cuts=((-0.030, -0.022, -0.044, -0.040, 0.0009),)),
    "survivor2": dict(extra=[(_H % "round", 0.6), (_H % "fat-incr", 0.5), (_H % "age-incr", 0.8), (_E % "nose-left-dilatation", 0.6), (_E % "nose-right-dilatation", 0.6), (_E % "eye-left-slit", 0.5), (_E % "eye-right-slit", 0.5)],
                      age=0.80, hair=((0.23, 0.215, 0.20), 0.022, 0.3), beard=((0.24, 0.225, 0.205), 0.012, 1.0), grey=0.5, hat=("cap", (0.16, 0.12, 0.08)), yaw=-6, dx=0.040, cuts=((-0.004, -0.030, 0.006, -0.036, 0.0012),)),
    "survivor3": dict(extra=[(_H % "invertedtriangular", 0.4), (_E % "mouth-compression", 0.3), (_E % "eyebrows-left-down", 0.25), (_E % "eyebrows-right-down", 0.25)], age=0.46,
                      hair=((0.085, 0.036, 0.016), 0.21, 1.2), beard=None, grey=0.0, hat=("beanie", (0.25, 0.055, 0.04)), yaw=6, cuts=((0.034, -0.030, 0.050, -0.037, 0.0008), (-0.036, 0.016, -0.026, 0.028, 0.0008))),
    "civilian": dict(extra=[(_H % "rectangular", 0.7), (_H % "scale-vert-incr", 0.35), (_H % "fat-decr", 0.8), (_E % "eyebrows-left-inner-up", 0.6), (_E % "eyebrows-right-inner-up", 0.6)], race={"caucasian": 0.8, "asian": 0.2},
                     age=0.66, hair=((0.10, 0.075, 0.055), 0.026, 0.3), beard=((0.13, 0.10, 0.08), 0.0045, 0.8), grey=0.35, hat=("beanie", (0.055, 0.08, 0.115)), yaw=-4, cuts=((0.012, 0.024, 0.030, 0.032, 0.0011),)),
}


def _fbm(n, seed, base=3, octv=5):
    r = np.random.default_rng(seed); out = np.zeros((n, n)); amp = 1.0; tot = 0.0
    yy, xx = np.mgrid[0:n, 0:n] / n
    for o in range(octv):
        c = base * 2 ** o; g = r.random((c + 2, c + 2))
        x = xx * c; y = yy * c; xi = x.astype(int); yi = y.astype(int); fx = x - xi; fy = y - yi
        fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
        out += amp * ((g[yi, xi] * (1 - fx) + g[yi, xi + 1] * fx) * (1 - fy) + (g[yi + 1, xi] * (1 - fx) + g[yi + 1, xi + 1] * fx) * fy)
        tot += amp; amp *= 0.55
    return out / tot


def _light(name, kind, d, energy, col, **kw):
    li = bpy.data.lights.new(name, kind); li.energy = energy; li.color = col
    for k, v in kw.items():
        setattr(li, k, v)
    ob = bpy.data.objects.new(name, li); sc.collection.objects.link(ob)
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    KEEP.add(ob)
    return ob


def _arr(me, name):
    n = len(me.vertices); a = np.empty(n * 3, np.float32)
    if name == "co":
        me.vertices.foreach_get("co", a)
    else:
        me.attributes[name].data.foreach_get("vector", a)
    return a.reshape(n, 3)


def _rigid(P, Q):
    """P -> Q en iyi katı dönüşüm."""
    cp, cq = P.mean(0), Q.mean(0)
    U, _, Vt = np.linalg.svd((P - cp).T @ (Q - cq))
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    M = Matrix.Identity(4)
    for i in range(3):
        for j in range(3):
            M[i][j] = R[i, j]
        M[i][3] = (cq - R @ cp)[i]
    return M


def _mesh(B, name, V, F, mat, rest=True, smooth=True, M=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if rest:
        a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.asarray(V, np.float32).ravel())
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    if M is not None:
        ob.matrix_world = M
    B.coll.objects.link(ob); B.meshes.append(me)
    return ob


def _strand_mat(name, col, grey=0.0, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nb = NB(m)
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    h = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); inf = nt.nodes.new("ShaderNodeHairInfo")
    rnd = inf.outputs["Random"]
    c = nb.mix(rnd, tuple(x * 0.30 for x in col), tuple(min(1.0, x * 0.85) for x in col))
    if grey > 0:
        g = nb.math("LESS_THAN", nb.math("FRACT", nb.math("MULTIPLY", rnd, 37.13)), grey)
        c = nb.mix(nb.math("MULTIPLY", g, 0.8), c, (0.30, 0.285, 0.26))
    nt.links.new(c, h.inputs["Color"])
    h.inputs["Roughness"].default_value = rough; h.inputs["Radial Roughness"].default_value = 0.55
    nt.links.new(h.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def _strands(B, name, P, rad0, mat, M=None):
    """P: [n, k, 3] nokta dizisi; uca doğru incelir."""
    n, k = P.shape[:2]
    if n == 0:
        return
    hc = bpy.data.hair_curves.new(name); hc.add_curves([k] * n)
    hc.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel())
    r = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    t = np.linspace(0, 1, k); w = (1 - 0.75 * t ** 2.2)
    r.data.foreach_set("value", (np.asarray(rad0, np.float32).reshape(-1, 1) * w[None]).astype(np.float32).ravel() if np.ndim(rad0) else np.tile(rad0 * w, n).astype(np.float32))
    hc.materials.append(mat)
    ob = bpy.data.objects.new(name, hc)
    if M is not None:
        ob.matrix_world = M
    B.coll.objects.link(ob)
    return ob


def _scatter(V, N, T, mask, n, rng):
    """Üçgenlerin (T) mask'lı olanlarından alanla orantılı n kök: konum, normal."""
    T = T[mask]
    if len(T) == 0:
        return np.zeros((0, 3)), np.zeros((0, 3))
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    ar = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    i = rng.choice(len(T), n, p=ar / ar.sum())
    u, v = rng.random(n), rng.random(n); f = u + v > 1; u[f] = 1 - u[f]; v[f] = 1 - v[f]
    p = a[i] + (b[i] - a[i]) * u[:, None] + (c[i] - a[i]) * v[:, None]
    na, nb_, nc = N[T[i, 0]], N[T[i, 1]], N[T[i, 2]]
    nn = na + (nb_ - na) * u[:, None] + (nc - na) * v[:, None]
    return p, nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-6)[:, None]


def _grow(p, n, d, L, k, rng, lift=0.35, curl=0.15, grav=0.0, clump=0):
    """Kökten başlayan teller: önce normal yönünde kalkar, sonra d yönüne yatar; curl düzensizlik, clump tutam sayısı."""
    m = len(p); t = np.linspace(0, 1, k)[None, :, None]
    L = np.broadcast_to(L, (m,)) * rng.uniform(0.6, 1.15, m)
    w = rng.normal(0, 1, (m, 3)); d = d + w * curl; d /= np.linalg.norm(d, axis=1)[:, None]
    P = p[:, None] + (n[:, None] * lift * (t - 0.55 * t * t) + d[:, None] * (0.55 * t + 0.45 * t * t)) * L[:, None, None]
    P[..., 2] -= grav * (t[..., 0] ** 2) * L[:, None]
    ph = rng.uniform(0, 6.28, (m, 2)); am = L * 0.05 * (1 + 3 * curl)
    s = np.cross(d, n); s /= np.maximum(np.linalg.norm(s, axis=1), 1e-6)[:, None]
    P += (s[:, None] * np.sin(t * 7 + ph[:, 0][:, None, None]) + n[:, None] * np.cos(t * 6 + ph[:, 1][:, None, None]) * 0.4) * (am[:, None, None] * t)
    if clump:
        from scipy.spatial import cKDTree
        ci = rng.choice(m, max(1, min(clump, m)), replace=False)
        j = ci[cKDTree(p[ci]).query(p)[1]]
        k_ = (0.72 * t ** 1.3) * rng.uniform(0.5, 1.0, (m, 1, 1))
        P = P * (1 - k_) + (P[j] - p[j][:, None] * 0.35 + p[:, None] * 0.35) * k_
    return P


class _Head:
    """Dinlenme uzayında baş yüzeyi: ışın atma ve yarıçap haritaları."""

    def __init__(self, ch, body):
        J = ch.h.joints
        self.R = _arr(body, "rest"); self.ez = J["joint-l-eye"].z; self.ey = J["joint-l-eye"].y
        self.J = J
        n = len(body.loop_triangles) if body.loop_triangles else 0
        body.calc_loop_triangles(); T = np.empty(len(body.loop_triangles) * 3, np.int32); body.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
        c = self.R[T].mean(1)
        self.T = T[(c[:, 2] > self.ez - 0.24) & (np.abs(c[:, 0]) < 0.13)]
        e1 = self.R[self.T[:, 1]] - self.R[self.T[:, 0]]; e2 = self.R[self.T[:, 2]] - self.R[self.T[:, 0]]
        fn = np.cross(e1, e2); N = np.zeros_like(self.R)
        for i in range(3):
            np.add.at(N, self.T[:, i], fn)
        self.N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        self.C = self.R[self.T].mean(1)
        up = self.R[self.T].reshape(-1, 3); up = up[up[:, 2] > self.ez]
        self.c = np.array([0.0, (up[:, 1].min() + up[:, 1].max()) / 2, self.ez + 0.02]); self.top = up[:, 2].max()
        self.bv = BVHTree.FromPolygons([Vector(v) for v in self.R], [tuple(int(i) for i in t) for t in self.T])

    def hit(self, o, d, far=0.5):
        """Dışarıdan içeri: o + d*far noktasından başa doğru ilk değen nokta."""
        o = Vector(o); d = Vector(d).normalized()
        q = self.bv.ray_cast(o + d * far, -d, far)
        return (np.array(q[0]), np.array(q[1])) if q[0] is not None else (None, None)

    def crown(self, zrim, nu=360, nv=90, sig=(6, 5)):
        """Başın üstünü saran ızgara: [nv, nu] yarıçap + yönler. zrim(açı) alt kenarın yüksekliği (açı 0 = ön)."""
        from scipy import ndimage as ndi
        U = np.linspace(0, 2 * np.pi, nu, endpoint=False); D = np.zeros((nv, nu, 3)); r = np.zeros((nv, nu))
        o = self.c
        for j, u in enumerate(U):
            h = np.array([math.sin(u), -math.cos(u), 0.0]); z = zrim(u)
            # alt kenarın eğim açısı: kenar yarıçapı ~0.085
            a1 = math.atan2(z - o[2], 0.088)
            for i in range(nv):
                a = math.pi / 2 + (a1 - math.pi / 2) * (i / (nv - 1.0)) ** 0.9
                D[i, j] = h * math.cos(a) + np.array([0, 0, 1.0]) * math.sin(a)
        for i in range(0, nv, 3):
            for j in range(0, nu, 6):
                q, _ = self.hit(o, D[i, j]); r[i, j] = np.linalg.norm(q - o) if q is not None else np.nan
        s = r[::3, ::6]; s = np.where(np.isnan(s), np.nanmean(s, 1, keepdims=True), s)
        # kulak çıkıntısı bastırılır, saç hacmi eklenir
        s = ndi.gaussian_filter(np.minimum(s, ndi.median_filter(np.concatenate([s[:, -8:], s, s[:, :8]], 1), (5, 9), mode="nearest")[:, 8:-8] + 0.004), (1.2, 2.0), mode=("nearest", "wrap"))
        r = ndi.zoom(np.concatenate([s, s[:, :1]], 1), ((nv) / s.shape[0], (nu + 6) / (s.shape[1] + 1)), order=1, mode="nearest")[:nv, :nu]
        r = ndi.gaussian_filter(r, sig, mode=("nearest", "wrap"))
        r[0] = r[0].mean()
        return U, D, r


def _grid(nv, nu, wrap=True):
    F = []
    for i in range(nv - 1):
        for j in range(nu if wrap else nu - 1):
            k = (j + 1) % nu
            F.append((i * nu + j, (i + 1) * nu + j, (i + 1) * nu + k, i * nu + k))
    return F


def _wool(name, col):
    m, nb, b = new_mat(name); r = nb.rest()
    a = nb.noise(r, 260.0, 3.0, 0.7); big = nb.noise(r, 22.0, 5.0, 0.6)
    c = nb.mix(a, tuple(x * 0.45 for x in col), tuple(min(1, x * 1.55) for x in col))
    c = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", big, 0.5, clamp=True), 2.2, None, True), c, (0.10, 0.085, 0.065))
    c = nb.mix(nb.math("MULTIPLY", nb.attr("cavity"), 0.75), c, tuple(x * 0.18 for x in col))
    nb.link(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.95
    b.inputs["Sheen Weight"].default_value = 0.35; b.inputs["Sheen Roughness"].default_value = 0.5
    bu = nb.node("ShaderNodeBump", i_Strength=0.6, i_Distance=0.002); nb.link(a, bu.inputs["Height"]); nb.link(bu.outputs["Normal"], b.inputs["Normal"])
    return m


def _set_cav(ob, a):
    q = ob.data.attributes.new("cavity", "FLOAT", "POINT"); q.data.foreach_set("value", np.asarray(a, np.float32).ravel())


def _beanie(B, H, col, M, rng):
    ez, ey = H.ez, H.ey
    zr = lambda u: ez + 0.004 + 0.030 * (0.5 + 0.5 * math.cos(u)) ** 1.4 - 0.012 * (0.5 - 0.5 * math.cos(u))
    U, D, r = H.crown(zr, 720, 150)
    nv, nu = r.shape; o = H.c; v = np.linspace(0, 1, nv)[:, None]
    mat = _wool("wool", col)
    noise_ = lambda s, a: np.array([[noise.noise(Vector(D[i, j] * s)) for j in range(0, nu, 8)] for i in range(0, nv, 5)]) * a
    from scipy import ndimage as ndi
    big = ndi.zoom(noise_(3.2, 0.007), (nv / 30.0, nu / 90.0), order=3, mode="wrap")[:nv, :nu]
    rib = np.abs(np.sin(U * 48))[None] ** 0.7
    stitch = 0.5 + 0.5 * np.sin(v * nv * 0.95 + (U * 96)[None])
    fade = np.clip(v * 5, 0, 1)
    # gövde: tepe hafif arkaya sarkar
    R = r + 0.011 + big * np.clip(1.2 - v, 0, 1) + 0.0016 * rib * fade + 0.0004 * stitch
    P = o + D * R[..., None]
    sag = np.clip(1 - v * 1.7, 0, 1) ** 1.5
    P[..., 1] += 0.016 * sag; P[..., 2] += 0.010 * sag
    ob = _mesh(B, "bere", P.reshape(-1, 3), _grid(nv, nu), mat, M=M); _set_cav(ob, (1 - rib) ** 2 * fade * np.ones_like(v))
    # katlanmış kenar: dışa kıvrılan kalın şerit
    i0 = int(nv * 0.66); w = nv - i0; n2 = 40
    prof = np.linspace(0, 1, n2); zi = np.clip(i0 + (w - 1) * np.sin(np.minimum(prof * 1.12, 1.0) * np.pi / 2), 0, nv - 1)
    off = 0.0145 + 0.0055 * np.sin(np.clip(prof, 0, 1) * np.pi) ** 0.5 - 0.007 * np.clip((prof - 0.9) / 0.1, 0, 1)
    rr = np.stack([ndi.map_coordinates(r + big * 0.4, [np.full(nu, z), np.arange(nu)], order=1) for z in zi])
    DD = np.stack([np.stack([ndi.map_coordinates(D[..., c], [np.full(nu, z), np.arange(nu)], order=1) for c in range(3)], -1) for z in zi])
    wob = ndi.gaussian_filter1d(rng.normal(0, 1, nu), 14, mode="wrap"); wob = wob / np.abs(wob).max() * 0.0018
    R2 = rr + off[:, None] + 0.0021 * rib + wob[None]
    P2 = o + DD * R2[..., None]
    ob = _mesh(B, "kenar", P2.reshape(-1, 3), _grid(n2, nu), mat, M=M); _set_cav(ob, (1 - rib) ** 2 * np.ones((n2, 1)))
    # tüy: seyrek kısa lifler
    fz = _strand_mat("tuy", tuple(min(1, c * 1.7 + 0.02) for c in col), 0.0, 0.8)
    for Q, m_ in ((P, 5200), (P2, 5200)):
        i = rng.integers(4, Q.shape[0] - 1, m_); j = rng.integers(0, nu, m_)
        p = Q[i, j]; n = p - o; n /= np.linalg.norm(n, axis=1)[:, None]
        d = np.cross(n, rng.normal(0, 1, (m_, 3)))
        _strands(B, "tuy", _grow(p, n, d, 0.0042, 5, rng, 0.7, 0.8), 0.00005, fz, M)
    return zr


def _paint(name, col):
    m, nb, b = new_mat(name); r = nb.rest()
    a = nb.noise(r, 30.0, 8.0, 0.68); f = nb.noise(r, 9.0, 6.0, 0.62); g = nb.noise(r, 150.0, 3.0, 0.6)
    c = nb.mix(f, tuple(x * 0.6 for x in col), tuple(min(1, x * 1.35) for x in col))
    dust = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 16.0, 7.0, 0.66), 0.48, clamp=True), 4.0, None, True)
    c = nb.mix(nb.math("MULTIPLY", dust, 0.6), c, (0.20, 0.165, 0.12))
    sp = nb.node("ShaderNodeMapping"); sp.inputs["Scale"].default_value = (1.0, 1.0, 9.0); sp.inputs["Rotation"].default_value = (0.5, 0.9, 0.3); nb.link(r, sp.inputs["Vector"])
    s = nb.noise(sp.outputs[0], 34.0, 6.0, 0.7)
    sc_ = nb.math("MULTIPLY", nb.math("SUBTRACT", s, 0.635, clamp=True), 22.0, None, True)
    ch = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.math("ADD", a, nb.math("MULTIPLY", nb.attr("cavity"), 0.16)), 0.63, clamp=True), 18.0, None, True)
    k = nb.math("MAXIMUM", sc_, ch)
    c = nb.mix(k, c, nb.mix(g, (0.10, 0.045, 0.022), (0.24, 0.20, 0.17)))
    nb.link(c, b.inputs["Base Color"]); nb.link(nb.math("MULTIPLY", k, 0.6), b.inputs["Metallic"])
    nb.link(nb.math("MULTIPLY_ADD", k, -0.22, 0.66), b.inputs["Roughness"])
    bu = nb.node("ShaderNodeBump", i_Strength=0.35, i_Distance=0.0015); nb.link(nb.math("SUBTRACT", nb.math("MULTIPLY", g, 0.5), k), bu.inputs["Height"]); nb.link(bu.outputs["Normal"], b.inputs["Normal"])
    return m


def _helmet(B, H, col, M, rng):
    from scipy import ndimage as ndi
    ez = H.ez
    zr = lambda u: ez + 0.018 + 0.022 * (0.5 + 0.5 * math.cos(u)) ** 1.6 - 0.030 * math.sin(u / 2) ** 6 - 0.010 * abs(math.sin(u)) ** 3
    U, D, r = H.crown(zr, 360, 110, (16, 14))
    nv, nu = r.shape; o = H.c; v = np.linspace(0, 1, nv)[:, None]
    r = ndi.gaussian_filter(r, (22, 18), mode=("nearest", "wrap"))
    fl = np.clip((v - 0.80) / 0.2, 0, 1)
    R = r + 0.024 + 0.020 * fl ** 1.7 * (0.55 + 0.45 * np.cos(U)[None] ** 2)
    dent = np.array([math.sin(-0.7) * 0.8, -math.cos(-0.7) * 0.8, 0.62]); dent /= np.linalg.norm(dent)
    R -= 0.0042 * np.exp(-((1 - (D @ dent)) / 0.012) ** 1.0)
    P = o + D * R[..., None]
    P[..., 2] = np.where(v < 0.5, P[..., 2] - 0.004 * (1 - v * 2) ** 2, P[..., 2])
    # kenar: dışa kıvrık ince bilezik, sonra iç yüz
    e = P[-1]; ou = e - o; ou[:, 2] = 0; ou /= np.linalg.norm(ou, axis=1)[:, None]
    ring = [e + ou * (0.0022 * math.sin(a)) + np.array([0, 0, -0.0022 + 0.0022 * math.cos(a)]) for a in np.linspace(0.3, math.pi, 7)]
    inn = [e - ou * (0.0035 + 0.02 * q) + np.array([0, 0, -0.0022 + 0.05 * q]) for q in np.linspace(0, 1, 6)]
    A = np.concatenate([P, np.stack(ring), np.stack(inn)])
    ob = _mesh(B, "migfer", A.reshape(-1, 3), _grid(len(A), nu), _paint("boya", col), M=M)
    cv = np.zeros(A.shape[:2]); cv[nv - 4:nv + 6] = 1.0; _set_cav(ob, cv)
    # çene kayışı: iki yandan çene altına
    lea = plain_mat("kayis", (0.075, 0.045, 0.026), 0.6, 0.0, 0.3, 60.0, 0.3)
    for y0, y1 in ((H.ey + 0.075, H.ey + 0.030), (H.ey + 0.105, H.ey + 0.034)):
        pts = []; cz = ez - 0.055
        for a in np.linspace(-0.30, 1.0, 26):
            for_ = a
        for sgn in (-1, 1):
            q = []
            for t in np.linspace(0, 1, 26):
                a = 0.42 - t * (0.42 + math.pi / 2)
                yy = y0 + (y1 - y0) * min(1.0, t * 1.15)
                p, n = H.hit((0, yy, cz), (sgn * math.cos(a), 0, math.sin(a)), 0.3)
                if p is not None:
                    q.append(np.array(p) + np.array(n) * 0.0062)
            if len(q) < 8:
                continue
            q = ndi.gaussian_filter1d(np.array(q), 2.2, axis=0, mode="nearest")
            tn = np.gradient(q, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]
            nn = q - np.array([0, q[:, 1].mean(), cz]); nn[:, 1] *= 0.2; nn -= (nn * tn).sum(1)[:, None] * tn; nn /= np.linalg.norm(nn, axis=1)[:, None]
            sd = np.cross(tn, nn); w = 0.0062
            V = np.concatenate([np.stack([q - sd * w + nn * 0.001, q - sd * w - nn * 0.001, q + sd * w - nn * 0.001, q + sd * w + nn * 0.001], 1)])
            k = len(q); F = [(i * 4 + a_, i * 4 + (a_ + 1) % 4, (i + 1) * 4 + (a_ + 1) % 4, (i + 1) * 4 + a_) for i in range(k - 1) for a_ in range(4)]
            _mesh(B, "kayis", V.reshape(-1, 3), F, lea, smooth=False, M=M)
    return zr


def _cap(B, H, col, M, rng):
    from scipy import ndimage as ndi
    ez, ey = H.ez, H.ey
    zr = lambda u: ez + 0.020 + 0.022 * (0.5 + 0.5 * math.cos(u))
    U, D, r = H.crown(zr, 480, 110, (9, 9))
    nv, nu = r.shape; o = H.c; v = np.linspace(0, 1, nv)[:, None]
    big = np.array([[noise.noise(Vector(D[i, j] * 4.5 + np.array([3.0, 1, 2]))) for j in range(0, nu, 8)] for i in range(0, nv, 5)])
    big = ndi.zoom(big, (5, 8), order=3, mode="wrap")[:nv, :nu]
    seam = np.exp(-(np.abs(((U / (2 * np.pi) * 6 + 0.5) % 1) - 0.5) * 2 * np.pi / 6 * 0.09 / 0.0011) ** 2)[None] * np.clip(v * 3, 0, 1)
    front = np.clip(np.cos(U), 0, 1)[None] ** 2
    R = r + 0.010 + 0.004 * big * (0.4 + v) + 0.012 * front * np.exp(-((v - 0.55) / 0.3) ** 2) - 0.0014 * seam
    P = o + D * R[..., None]
    mat = cloth2("kasket", "cotton_jersey", col, 0.16, dirt=0.7, wear=0.6, sheen=0.1)
    ob = _mesh(B, "kasket", P.reshape(-1, 3), _grid(nv, nu), mat, M=M)
    band = np.stack([P[-1] - (D[-1] * 0.0045), P[-1] - D[-1] * 0.0045 + np.array([0, 0, 0.02])]); A = np.concatenate([P[-1:], band])
    _mesh(B, "kasketic", A.reshape(-1, 3), _grid(3, nu), mat, M=M)
    # siperlik
    n = 60; m_ = 22; Vt = []; L = 0.068
    ang = np.linspace(-1.08, 1.08, n)
    base = np.stack([np.interp(ang % (2 * np.pi), np.append(U, 2 * np.pi), np.append(P[-1, :, c], P[-1, 0, c])) for c in range(3)], -1)
    for side in (0.0013, -0.0013):
        for q in np.linspace(0, 1, m_):
            ln = L * np.sqrt(np.clip(1 - (ang / 1.10) ** 2, 0, 1)) ** 0.9
            p = base.copy(); p[:, 1] -= ln * q; p[:, 0] *= 1 - 0.05 * q
            p[:, 2] += -0.006 - 0.016 * q - 0.20 * np.abs(p[:, 0]) ** 1.0 * (0.25 + 0.75 * q) * 0.9 + side
            Vt.append(p)
    Vt = np.stack(Vt); F = _grid(m_, n, False); F2 = [tuple(x + m_ * n for x in f[::-1]) for f in F]
    rim = [((m_ - 1) * n + j, (m_ - 1) * n + j + 1, (2 * m_ - 1) * n + j + 1, (2 * m_ - 1) * n + j) for j in range(n - 1)]
    _mesh(B, "siperlik", Vt.reshape(-1, 3), F + F2 + rim, mat, M=M)
    return zr


def _collar(B, ch, col_mat, M, H, open_=0.42):
    """Gömlek yakası: boynu saran, öne açık, dışa devrilen kumaş."""
    nk = H.J["joint-neck"]; zc = nk.z - 0.012; yc = nk.y + 0.004
    n = 120; ang = np.linspace(open_, 2 * np.pi - open_, n)
    prof = [(0.000, -0.012), (0.001, 0.010), (0.003, 0.028), (0.006, 0.037), (0.011, 0.038), (0.016, 0.030), (0.021, 0.014), (0.027, -0.006), (0.034, -0.022), (0.040, -0.034)]
    V = []
    for off, h in prof:
        for a in ang:
            t = min(a, 2 * np.pi - a); fr = math.exp(-((t - open_) / 0.35) ** 2)
            rx, ry = 0.066, 0.070
            x = math.sin(a) * (rx + off * (1 + 0.5 * fr)); y = yc - math.cos(a) * (ry + off * (1 + 0.5 * fr))
            w = 0.0035 * noise.noise(Vector((a * 2.4, off * 40, 1.0)))
            V.append((x * (1 + w * 10), y, zc + h * (1 - 0.25 * fr) - 0.030 * math.cos(a) * 0.9 - (0.012 * fr if off > 0.012 else 0) + w))
    # iç gömlek: yakanın altındaki boşluğu kapatan koyu kumaş
    ic = []
    for off, h in ((-0.004, 0.012), (0.002, 0.010), (0.010, -0.004), (0.024, -0.034), (0.045, -0.075)):
        for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
            ic.append((math.sin(a) * (0.064 + off * 1.15), yc - math.cos(a) * (0.066 + off * 0.8), zc - 0.004 + h - 0.024 * math.cos(a)))
    _mesh(B, "icgomlek", np.array(ic), _grid(5, n), cloth2("ic", "cotton_jersey", (0.075, 0.072, 0.066), 0.3, dirt=0.4, wear=0.3), M=M)
    ob = _mesh(B, "yaka", np.array(V), _grid(len(prof), n, False), col_mat, M=M)
    md = ob.modifiers.new("k", "SOLIDIFY"); md.thickness = 0.0028; md.offset = 0
    md = ob.modifiers.new("s", "SUBSURF"); md.levels = md.render_levels = 2
    return ob


def _eyes(B, ch, H, M):
    """Göz küresi (helper-l-eye): damarlı ak, kahverengi iris, ıslak kornea."""
    import human as hu
    base = hu._load_base()
    for sd, sg in (("l", 1), ("r", -1)):
        ids = sorted({i for fi in base["g"]["helper-%s-eye" % sd] for i in base["f"][fi][0]})
        P = np.array([ch.h.co[i] for i in ids]); c = P.mean(0); r = float(np.median(np.linalg.norm(P - c, axis=1)))
        m, nb, b = new_mat("goz" + sd)
        g = nb.attr("rest", "Vector"); sep = nb.node("ShaderNodeSeparateXYZ"); nb.link(g, sep.inputs[0])
        rr = nb.math("SQRT", nb.math("ADD", nb.math("POWER", sep.outputs[0], 2.0), nb.math("POWER", sep.outputs[2], 2.0)))
        iris = nb.math("LESS_THAN", rr, 0.47); pup = nb.math("LESS_THAN", rr, 0.20); lim = nb.math("MULTIPLY", nb.math("SUBTRACT", rr, 0.36, clamp=True), 9.0, None, True)
        nz = nb.noise(g, 9.0, 4.0, 0.7)
        w = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", rr, 0.45, clamp=True), 1.2, None, True), (0.50, 0.45, 0.40), (0.36, 0.17, 0.13))
        ir = nb.mix(nz, (0.045, 0.024, 0.012), (0.12, 0.068, 0.032)); ir = nb.mix(lim, ir, (0.02, 0.012, 0.008))
        c_ = nb.mix(iris, w, ir); c_ = nb.mix(pup, c_, (0.002, 0.002, 0.002))
        nb.link(c_, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.12; b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.03
        nu, nv = 48, 32; V = []; Rn = []
        look = Matrix.Rotation(math.radians(-7), 3, "Z") @ Matrix.Rotation(math.radians(2), 3, "X")
        for i in range(nv):
            a = math.pi * i / (nv - 1)
            for j in range(nu):
                t = 2 * math.pi * j / nu; d = Vector((math.sin(a) * math.cos(t), -math.cos(a), math.sin(a) * math.sin(t)))
                k = 1.0 + 0.045 * max(0.0, 1 - (a / 0.5) ** 2)
                Rn.append(tuple(d)); V.append(tuple(np.array(look @ d) * r * 0.985 * k + c))
        ob = _mesh(B, "goz", np.array(V), _grid(nv, nu), m, rest=False, M=M)
        q = ob.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); q.data.foreach_set("vector", np.array(Rn, np.float32).ravel())


def _skin(m, face):
    """Yakın çekim derisi: deri altı ışık, gözenek, yağlı alın; is ve kir lekeleri."""
    b = m.node_tree.nodes.get("Principled BSDF"); nb = NB(m)
    if b is None:
        return
    old = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
    r = nb.rest()
    pore = nb.noise(r, 620.0, 2.0, 0.5); wr = nb.noise(r, 120.0, 5.0, 0.65); fl = nb.noise(r, 34.0, 6.0, 0.62)
    if old is not None:
        c = nb.mix(0.62, old, (0.40, 0.225, 0.150), "MIX")
        c = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", fl, 0.5, clamp=True), 2.0, None, True), c, (0.36, 0.135, 0.095))
        gr = nb.noise(r, 19.0, 8.0, 0.7, 0.8)
        c = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", gr, 0.52, clamp=True), 4.2, None, True), c, (0.075, 0.052, 0.038))
        c = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", 0.52, pore, clamp=True), 1.1, None, True), c, (0.17, 0.085, 0.055))
        gr2 = nb.noise(r, 9.0, 9.0, 0.74, 1.2)
        c = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", gr2, 0.50, clamp=True), 3.4, None, True), c, (0.060, 0.043, 0.032))
        sep = nb.node("ShaderNodeSeparateXYZ"); nb.link(r, sep.inputs[0])
        for (x0, z0, x1, z1, w) in face.get("cuts", ()):      # çizik: göze göre (x, z) iki uç, genişlik (m)
            dx, dz = x1 - x0, z1 - z0; L2 = dx * dx + dz * dz
            X = nb.math("SUBTRACT", sep.outputs[0], x0); Z = nb.math("SUBTRACT", sep.outputs[2], face["ez"] + z0)
            t = nb.math("DIVIDE", nb.math("ADD", nb.math("MULTIPLY", X, dx), nb.math("MULTIPLY", Z, dz)), L2, None, True)
            ex = nb.math("SUBTRACT", X, nb.math("MULTIPLY", t, dx)); ez_ = nb.math("SUBTRACT", Z, nb.math("MULTIPLY", t, dz))
            d = nb.math("SQRT", nb.math("ADD", nb.math("POWER", ex, 2.0), nb.math("POWER", ez_, 2.0)))
            d = nb.math("ADD", d, nb.math("MULTIPLY", nb.math("SUBTRACT", wr, 0.5), 0.0035))
            front = nb.math("LESS_THAN", sep.outputs[1], face["ey"] + 0.06)
            hale = nb.math("MULTIPLY", nb.math("SUBTRACT", 1.0, nb.math("DIVIDE", d, w * 4.5), clamp=True), front)
            ic = nb.math("MULTIPLY", nb.math("MULTIPLY", nb.math("SUBTRACT", 1.0, nb.math("DIVIDE", d, w), clamp=True), 2.5, None, True), front)
            c = nb.mix(nb.math("MULTIPLY", hale, 0.55), c, (0.30, 0.075, 0.055)); c = nb.mix(ic, c, (0.085, 0.010, 0.008))
        nb.link(c, b.inputs["Base Color"])
    for l in list(b.inputs["Roughness"].links):
        m.node_tree.links.remove(l)
    nb.link(nb.math("MULTIPLY_ADD", fl, 0.30, 0.33), b.inputs["Roughness"])
    b.inputs["Subsurface Weight"].default_value = 0.16; b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.18); b.inputs["Subsurface Scale"].default_value = 0.004
    bu = nb.node("ShaderNodeBump", i_Strength=0.55, i_Distance=0.0011)
    nb.link(nb.math("ADD", nb.math("MULTIPLY", pore, 0.5), wr), bu.inputs["Height"]); nb.link(bu.outputs["Normal"], b.inputs["Normal"])


def _coif(B, ch, H, F, M, zr, rng):
    """Saç, sakal, bıyık, kaş, kirpik: hepsi tel tel."""
    R, N, T, C = H.R, H.N, H.T, H.C; ez, ey = H.ez, H.ey
    ax = np.abs(C[:, 0]); mouth = H.J["joint-mouth"]
    col, L, wave = F["hair"]
    hm = _strand_mat("sac", col, F["grey"])
    ang = np.arctan2(C[:, 0], -(C[:, 1] - H.c[1])); rim = np.array([zr(a % (2 * math.pi)) for a in ang])
    side = C[:, 1] > ey + 0.055
    if L > 0.12:      # uzun saç: başlığın altından omuza dökülür, yüzü çerçeveler
        ms = (C[:, 2] > ez - 0.035) & (C[:, 2] < rim + 0.022) & (C[:, 1] > ey + 0.048)
        p, n = _scatter(R, N, T, ms, 15000, rng)
        k = 26; t = np.linspace(0, 1, k)[None, :, None]; m = len(p)
        ln = L * rng.uniform(0.55, 1.1, m); out = n * [1, 1, 0]; out /= np.maximum(np.linalg.norm(out, axis=1), 1e-3)[:, None]
        P = p[:, None] + out[:, None] * (0.016 * (1 - np.exp(-t * 7)) + 0.012 * t) + np.array([0, 0.012, 0])[None, None] * t
        P[..., 2] -= ln[:, None] * t[..., 0]
        # dalga ve tutam
        ci = rng.choice(m, 260, replace=False)
        from scipy.spatial import cKDTree
        j = cKDTree(p[ci]).query(p)[1]; ph = rng.uniform(0, 6.28, (260, 3)); am = rng.uniform(0.004, 0.010, 260) * wave
        s = np.cross(out, [0, 0, 1.0])
        P += s[:, None] * (np.sin(t * 9 + ph[j, 0][:, None, None]) * (am[j][:, None, None] * t)) + out[:, None] * (np.sin(t * 7 + ph[j, 1][:, None, None]) * (am[j][:, None, None] * 0.7 * t))
        kk = (0.66 * t ** 0.8) * rng.uniform(0.35, 1.0, (m, 1, 1)); lead = P[ci][j]; lead = lead + (P[..., 2:3] - lead[..., 2:3]) * np.array([0, 0, 1.0])
        P = P * (1 - kk) + lead * kk
        P += rng.normal(0, 0.0016, (m, 1, 3)) * t
        # boyna ve omza girmesin
        nk = H.J["joint-neck"]; q = P[..., :2] - np.array([0, nk.y])
        rr = np.linalg.norm(q, axis=-1); need = 0.074 + 0.05 * np.clip((ez - 0.13 - P[..., 2]) / 0.10, 0, 1); f = np.maximum(1.0, need / np.maximum(rr, 1e-3)); f = np.where(P[..., 2] < ez - 0.07, f, 1.0)
        P[..., :2] = np.array([0, nk.y]) + q * f[..., None]
        _strands(B, "sac", P, 0.000075, hm, M)
    else:
        ms = (C[:, 2] < rim + 0.012) & side & (C[:, 2] > ez - 0.030 - 0.055 * np.clip((C[:, 1] - ey - 0.10) / 0.06, 0, 1) - (0.03 if L > 0.04 else 0))
        ms &= ~((np.abs(C[:, 1] - H.J["joint-l-eye"].y - 0.098) < 0.022) & (C[:, 2] < ez + 0.012) & (ax > 0.074))      # kulak
        p, n = _scatter(R, N, T, ms, 12000, rng)
        d = np.tile(np.array([0, 0.45, -1.0]), (len(p), 1))
        _strands(B, "sac", _grow(p, n, d, L, 9, rng, 0.30, 0.22 + 0.2 * wave, 0.1, 420), 0.00007, hm, M)
    # kaşlar
    bm = _strand_mat("kas", tuple(c * 0.8 for c in (F["beard"][0] if F["beard"] else col)), F["grey"] * 0.6)
    for sg in (-1, 1):
        ps, ns, ds, ls = [], [], [], []
        for _ in range(520 if F["beard"] else 330):
            u = rng.random() ** 0.9; w = rng.normal(0, 1) * (0.0021 - 0.0012 * u) * (1.0 if F["beard"] else 0.72)
            x = sg * (0.0135 + 0.036 * u); z = ez + 0.0118 + 0.0062 * math.sin(min(1.0, u * 1.15) * 2.2) - 0.0045 * u + w
            q = H.bv.ray_cast(Vector((x, ey - 0.2, z)), Vector((0, 1, 0)), 0.4)
            if q[0] is None:
                continue
            ps.append(np.array(q[0])); ns.append(np.array(q[1])); ds.append([sg * (0.35 + 0.9 * u), 0.15 * u, 0.75 - 1.15 * u]); ls.append(0.0085)
        if ps:
            _strands(B, "kas", _grow(np.array(ps), np.array(ns), np.array(ds, float), np.array(ls), 6, rng, 0.22, 0.12), 0.00007, bm, M)
    # kirpik: üst kapak kenarı
    lm = _strand_mat("kirpik", (0.015, 0.012, 0.01)); base = human._load_base()
    for sd, sg in (("l", 1), ("r", -1)):
        ids = sorted({i for fi in base["g"]["helper-%s-eyelashes-1" % sd] + base["g"]["helper-%s-eyelashes-2" % sd] for i in base["f"][fi][0]})
        E = np.array([ch.h.co[i] for i in ids]); c = E.mean(0); e = E[E[:, 1] > np.percentile(E[:, 1], 45)]
        i = rng.integers(0, len(e), 170); p = e[i] + rng.normal(0, 0.0007, (170, 3)); upp = np.where(p[:, 2] > c[2], 1.0, -0.6)
        d = np.stack([(p[:, 0] - c[0]) * 28, np.full(170, -1.0), 0.45 * upp], 1); d /= np.linalg.norm(d, axis=1)[:, None]
        _strands(B, "kirpik", _grow(p, np.tile([0, -0.3, 0.6], (170, 1)) * upp[:, None], d, 0.0062 if not F["beard"] else 0.0045, 5, rng, 0.3, 0.12), 0.00006, lm, M)
    if not F["beard"]:
        return
    bc, bl, dens = F["beard"]
    sm = _strand_mat("sakal", bc, F["grey"], 0.4)
    mz = mouth.z; top = ez - 0.050 - 0.020 * np.clip((ax - 0.012) / 0.02, 0, 1) + 0.052 * np.clip((ax - 0.036) / 0.026, 0, 1) + 0.004 * np.sin(C[:, 0] * 260)
    lip = (C[:, 0] / 0.0245) ** 2 + ((C[:, 2] - (ez - 0.0725)) / 0.0098) ** 2 < 1.0
    ms = (C[:, 1] < H.c[1] + 0.012) & (C[:, 2] > ez - 0.138) & ((C[:, 2] > ez - 0.112) | (C[:, 1] < ey + 0.045)) & (C[:, 2] < top) & ~lip
    p, n = _scatter(R, N, T, ms, int(26000 * dens), rng)
    # yanakta seyrelen kenar
    axp = np.abs(p[:, 0]); tp = ez - 0.050 - 0.020 * np.clip((axp - 0.012) / 0.02, 0, 1) + 0.052 * np.clip((axp - 0.036) / 0.026, 0, 1)
    edge = np.clip((tp - p[:, 2]) / 0.016, 0.12, 1); keep = rng.random(len(p)) < edge; p, n, edge = p[keep], n[keep], edge[keep]
    mst = (p[:, 2] > ez - 0.0735) & (np.abs(p[:, 0]) < 0.03)      # bıyık yanlara taranır
    d = np.stack([np.sign(p[:, 0]) * 0.25 + p[:, 0] * 4, np.full(len(p), -0.30), np.full(len(p), -1.0)], 1)
    d[mst] = np.stack([np.sign(p[mst, 0]) * (0.55 + np.abs(p[mst, 0]) * 16), np.full(mst.sum(), -0.35), np.full(mst.sum(), -0.8)], 1)
    d -= (d * n).sum(1)[:, None] * n * 0.75; d /= np.linalg.norm(d, axis=1)[:, None]
    ln = bl * (0.45 + 0.55 * edge) * (1 + 0.9 * np.clip((ez - 0.085 - p[:, 2]) / 0.03, 0, 1) * (np.abs(p[:, 0]) < 0.04)); ln[mst] = min(bl, 0.0105) * 0.95
    _strands(B, "sakal", _grow(p, n, d, ln, 8, rng, 0.42, 0.30, 0.12, int(900 if bl > 0.006 else 0)), 0.000085, sm, M)


def run_portraits(only):
    global cam_x, cam_y, cam_z
    out = os.path.join(RAW, "portraits"); os.makedirs(out, exist_ok=True)
    old = (cam_x, cam_y, cam_z)
    az = math.radians(-45); el = math.radians(-3)
    cam_z = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))); cam_x = Vector((-math.sin(az), math.cos(az), 0)); cam_y = cam_z.cross(cam_x)
    sun.data.energy = 0.0
    _bg.inputs["Strength"].default_value = 0.16
    # anahtar: soldan sert sıcak (yanan varil); kenar: sağ arkadan soğuk; dolgu: önden çok zayıf
    _light("key", "SUN", (cam_x * -0.80 + cam_z * 0.50 + cam_y * 0.26).normalized(), 5.6, (1.0, 0.70, 0.44), angle=math.radians(7))
    _light("rim", "SUN", (cam_x * 0.80 - cam_z * 0.62 + cam_y * 0.5).normalized(), 2.5, (0.52, 0.68, 1.0), angle=math.radians(6))
    _light("fill", "SUN", (cam_x * 0.5 + cam_z * 0.9 + cam_y * 0.2).normalized(), 0.55, (0.7, 0.8, 1.0), angle=math.radians(40))
    P = {"pel.dz": -0.02, "pel.z": 12, "spine_01.x": 5, "spine_02.x": 4, "spine_03.x": 3, "spine_03.z": 6, "head.look": 1, "gaze.p": -3, "gaze.w": -6, "gaze.r": -4, "neck_01.x": 2,
         "fl.x": -0.1, "fl.y": -0.05, "fr.x": -0.1, "fr.y": 0.12, "gun.x": 0.13, "gun.y": -0.1, "gun.z": -0.40, "gun.p": 12, "gun.w": 52, "gun.r": -12,
         "rh.grip": 1, "lh.fore": 1, "rh.out": 0.4, "lh.out": 0.1}
    N_ = int(os.environ.get("PRES", "512"))
    for i, (body, name) in enumerate(PORTRAITS.items()):
        f = os.path.join(out, body + ".png")
        if (only and body not in only) or (os.path.exists(f) and not os.environ.get("FORCE")):
            continue
        F = FACE[body]; rng = np.random.default_rng(100 + i)
        sp = dict(SPECS[name], hair=None, beard=None, hat=None, helmet=None, backpack=None, rucksack=None, extra=list(SPECS[name].get("extra", ())) + F["extra"], age=F["age"])
        if F.get("race"):
            sp["race"] = F["race"]
        ch = make_char(name, sp)
        B = bake(ch, P, Matrix(), True, 0.0)
        bi = max((j for j, k in enumerate(B.keys) if "body" in k), key=lambda j: len(B.V[j]))
        if os.environ.get("KEYS"):
            print("PARCA", [(k, len(v), [round(float(x), 2) for x in v.mean(0)]) for k, v in zip(B.keys, B.V)], flush=True)
        body_me = B.meshes[bi]
        obs = {k: o for k, o in zip(B.keys, list(B.coll.objects))}
        for k, o in list(obs.items()):      # yakın çekimde yerine gerçeği konan parçalar
            if any(q in k for q in ("_brow", "_iris")):
                B.coll.objects.unlink(o)
        for k, o in obs.items():
            if "_scarf" in k:
                md = o.modifiers.new("s", "SUBSURF"); md.levels = md.render_levels = 3
                tx = bpy.data.textures.new("kir", "CLOUDS"); tx.noise_scale = 0.035; tx.noise_depth = 3
                md = o.modifiers.new("d", "DISPLACE"); md.texture = tx; md.strength = 0.010; md.mid_level = 0.5
            elif any(q in k for q in ("_shirt", "_vest", "_coat", "_jacket")):
                md = o.modifiers.new("y", "SMOOTH"); md.factor = 0.5; md.iterations = 9
                md = o.modifiers.new("s", "SUBSURF"); md.levels = md.render_levels = 1
        H = _Head(ch, body_me); V = B.V[bi]
        top = H.R[:, 2] > H.ez + 0.0
        M = _rigid(H.R[top].astype(float), V[top].astype(float))
        F = dict(F, ez=H.ez, ey=H.ey)
        for m in body_me.materials:
            _skin(m, F)
        _eyes(B, ch, H, M)
        kind, col = F["hat"]
        zr = {"beanie": _beanie, "helmet": _helmet, "cap": _cap}[kind](B, H, col, M, rng)
        _coif(B, ch, H, F, M, zr, rng)
        if body in ("survivor2", "civilian"):
            sh = SPECS[name]["shirt"]
            cm = cloth2("yakak", sh[0], sh[1], 0.35, dirt=0.5, wear=0.5, plaid=sh[2].get("plaid") if len(sh) > 2 else None)
            nm = ch.h.joints["joint-neck"]; near = (np.abs(H.R[:, 2] - nm.z) < 0.03) & (np.abs(H.R[:, 0]) < 0.09)
            _collar(B, ch, cm, _rigid(H.R[near].astype(float), V[near].astype(float)), H)
        # başın ortası karenin üst üçte birine
        hz = B.pts["head"]; sh_ = Matrix.Translation(Matrix.Rotation(-math.radians(45 - 26 + F["yaw"]), 3, "Z") @ (cam_x * F.get("dx", 0.030)) + Vector((0, 0, -(hz.z - 0.150))))      # dar çerçevede yüz ortada
        for ob in B.coll.objects:
            ob.matrix_world = sh_ @ ob.matrix_world
        bpy.context.view_layer.update()
        r = render_cells([(B, math.radians(45 - 26 + F["yaw"]))], N_, N_ / KARE, ("color",), max(args.samples, 32))
        a = np.clip(r["color"][0], 0, 1).astype(np.float64)
        q = N_ // PORTR
        if q > 1:       # önce alfayla çarp, sonra küçült
            a[..., :3] *= a[..., 3:4]; a = a.reshape(PORTR, q, PORTR, q, 4).mean((1, 3)); a[..., :3] /= np.maximum(a[..., 3:4], 1e-4)
        S_ = a.shape[0]
        yy, xx = np.mgrid[0:S_, 0:S_] / S_
        s = _fbm(S_, 5 + i); s2 = _fbm(S_, 50 + i, 2, 4)
        glow = np.exp(-((xx + 0.05) ** 2 / 0.22 + (yy - 0.55) ** 2 / 0.35))
        bg = (0.045 + 0.085 * np.clip(s * 1.7 - 0.45, 0, 1))[..., None] * np.array([0.92, 0.97, 1.0]) + (glow * (0.10 + 0.30 * np.clip(s2 * 1.8 - 0.5, 0, 1)))[..., None] * np.array([1.0, 0.56, 0.26])
        al = a[..., 3:4]
        c = a[..., :3] * al + bg * (1 - al)
        # öne geçen ince duman, köşe kararması, hafif tane
        c = c * (1 - 0.10 * s2[..., None]) + 0.04 * np.clip(s2 * 1.6 - 0.5, 0, 1)[..., None] * np.array([1.0, 0.75, 0.5]) * (yy[..., None] * 0.8 + 0.2)
        c = 1.22 * c ** 0.98 * np.array([1.03, 1.0, 0.96])
        c *= (1 - 0.55 * np.clip(((xx - 0.5) ** 2 + (yy - 0.45) ** 2) * 2.0, 0, 1))[..., None]
        c += np.random.default_rng(i).normal(0, 0.004, (S_, S_, 1))
        o = np.dstack([np.clip(c, 0, 1), np.ones((S_, S_))]).astype(np.float32)
        im = bpy.data.images.new("p", S_, S_, alpha=True)
        im.pixels.foreach_set(np.ascontiguousarray(o[::-1]).ravel())
        im.filepath_raw = f; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)
        free(B)
        print("CHAR portre", body, flush=True)
    cam_x, cam_y, cam_z = old
