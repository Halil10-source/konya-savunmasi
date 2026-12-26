"""Siper ve gar için ortak gerçekçi parçalar: alttakinin üstüne yayılan kum torbaları (yükseklik alanı), toz ve kir
katmanı, katı cisim fiziğiyle yığma. Ölçüler metre; yerel eksen: x düşmana, y hat boyunca (Blender'da y ters)."""
import bpy, bmesh, math, random, time
import numpy as np
from mathutils import Vector, Matrix
from common import *
import common
from common import _tex_layer
from ruinkit import fbm, raw_mesh


def smooth(e0, e1, q):
    t = np.clip((q - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ yükseklik alanı
class Heap:
    """Üstüne parça konan zemin: konan her şey alanı yükseltir, sonra gelen torba onun üstüne yayılır."""
    def __init__(self, x0, x1, y0, y1, res=0.02, base=0.0):
        self.x0, self.y0, self.res = x0, y0, res
        self.nx, self.ny = int((x1 - x0) / res) + 1, int((y1 - y0) / res) + 1
        self.X, self.Y = np.meshgrid(x0 + np.arange(self.nx) * res, y0 + np.arange(self.ny) * res, indexing="ij")
        self.H = np.full(self.X.shape, float(base))

    def copy(self):
        h = Heap.__new__(Heap)
        h.__dict__.update(self.__dict__); h.H = self.H.copy()
        return h

    def at(self, x, y, F=None):
        F = self.H if F is None else F
        i = np.clip((np.asarray(x) - self.x0) / self.res, 0, self.nx - 1.001); j = np.clip((np.asarray(y) - self.y0) / self.res, 0, self.ny - 1.001)
        a, b = i.astype(int), j.astype(int)
        u, v = i - a, j - b
        return (F[a, b] * (1 - u) + F[a + 1, b] * u) * (1 - v) + (F[a, b + 1] * (1 - u) + F[a + 1, b + 1] * u) * v

    def window(self, x, y, r):
        a, b = max(0, int((x - r - self.x0) / self.res)), min(self.nx, int((x + r - self.x0) / self.res) + 2)
        c, d = max(0, int((y - r - self.y0) / self.res)), min(self.ny, int((y + r - self.y0) / self.res) + 2)
        return slice(a, b), slice(c, d)

    def raster(self, objs):
        """Nesnelerin üst yüzünü alana işler (yukarıdan ışın)."""
        from mathutils.bvhtree import BVHTree
        dg = bpy.context.evaluated_depsgraph_get()
        vs, fs = [], []
        for inst in _meshes(objs, dg):
            me, mw = inst
            n = len(me.vertices)
            if not n:
                continue
            co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co)
            co = np.c_[co.reshape(-1, 3), np.ones(n)] @ np.array(mw).T
            me.calc_loop_triangles()
            t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t)
            fs.append(t.reshape(-1, 3) + sum(len(q) for q in vs)); vs.append(co[:, :3])
        if not vs:
            return
        V, F = np.concatenate(vs), np.concatenate(fs)
        # üçgenleri ızgaraya tara: köşe + kenar örnekleri yeterli yoğunlukta
        P = V[F]
        L = np.maximum(np.linalg.norm(P[:, 1] - P[:, 0], axis=1), np.linalg.norm(P[:, 2] - P[:, 0], axis=1))
        for n in (1, 2, 4, 8, 16, 32, 64, 128):
            m = (np.ceil(L / (self.res * 0.8)) <= n) & (np.ceil(L / (self.res * 0.8)) > n // 2) if n > 1 else np.ceil(L / (self.res * 0.8)) <= 1
            if not m.any():
                continue
            q = P[m]
            a, b = np.meshgrid(np.arange(n + 1) / n, np.arange(n + 1) / n)
            k = a + b <= 1.0001
            w = np.stack([1 - a[k] - b[k], a[k], b[k]], -1)
            for s in range(0, len(q), 4000):
                pts = np.einsum("tvc,wv->twc", q[s:s + 4000], w).reshape(-1, 3)
                i = np.round((pts[:, 0] - self.x0) / self.res).astype(int); j = np.round((-pts[:, 1] - self.y0) / self.res).astype(int)
                ok = (i >= 0) & (i < self.nx) & (j >= 0) & (j < self.ny)
                np.maximum.at(self.H, (i[ok], j[ok]), pts[ok, 2])


def _meshes(objs, dg):
    out = []
    for o in objs:
        if o.instance_type == "COLLECTION" and o.instance_collection:
            mw = o.matrix_world @ Matrix.Translation(-o.instance_collection.instance_offset)
            for c in o.instance_collection.all_objects:
                if c.type == "MESH":
                    out.append((c.data, mw @ c.matrix_world))
        elif o.type == "MESH":
            out.append((o.evaluated_get(dg).data if o.modifiers else o.data, o.matrix_world))
        elif o.type == "CURVE":
            continue
    return out


def _blur(z, r):
    for ax in (0, 1):
        p = [(0, 0), (0, 0)]; p[ax] = (r, r)
        q = np.pad(z, p, mode="edge")
        c = np.cumsum(q, ax, dtype=np.float64)
        c = np.concatenate([np.zeros_like(np.take(c, [0], ax)), c], ax)
        n = z.shape[ax]
        hi = np.take(c, np.arange(n) + 2 * r + 1, ax); lo = np.take(c, np.arange(n), ax)
        z = (hi - lo) / (2 * r + 1)
    return z


# ------------------------------------------------------------------ kum torbası
def _bag_top(u, v, H, full):
    """Torbanın kalınlığı: ortası dolgun, uçlara doğru sönen. u, v: [-1, 1]."""
    e = np.clip(1 - np.abs(u) ** 3.6, 0, 1) ** 0.54
    return H * (0.12 + 0.88 * e) * np.clip(1 - np.abs(v) ** 3.0, 0, 1) ** 0.40


def bag(heap, x, y, rz, rs, mat, coll, L=0.50, W=0.29, H=0.135, full=1.0, press=0.35, droop=0.03, nu=40, nt=32, free=False):
    """Heap'in üstüne bir torba yayar ve alanı yükseltir. full: doluluk (0.3 boşalmış … 1 dolu), press: alttakine uyma.
    free: havada dönen torba; altı düz değil, iki yanı da şişkin."""
    L *= rs.uniform(0.93, 1.07); W *= rs.uniform(0.93, 1.08) * (1.0 + 0.16 * (1 - full)); H *= rs.uniform(0.9, 1.1) * full
    c, s = math.cos(rz), math.sin(rz)
    # ayak izindeki zemin: yumuşatılmış alan + ortalama düzlem
    wi = heap.window(x, y, L * 0.75)
    Xw, Yw = heap.X[wi], heap.Y[wi]
    lx, ly = (Xw - x) * c + (Yw - y) * s, -(Xw - x) * s + (Yw - y) * c
    lx0, ly0 = lx, ly
    u, v = lx / (L / 2), ly / (W / 2)
    ins = (np.abs(u) < 1) & (np.abs(v) < 1)
    B = _blur(heap.H[wi], 3)
    if ins.sum() < 8:
        return None
    A_ = np.c_[lx[ins], ly[ins], np.ones(ins.sum())]
    z_ = B[ins]
    co, *_ = np.linalg.lstsq(A_, z_, rcond=None)
    co[:2] = np.clip(co[:2], -0.55, 0.55)
    # sert düzlem alttaki tepelere otursun
    res_ = z_ - A_ @ co
    lift = np.quantile(res_, 0.80) * 0.8
    pl = lambda a, b: co[0] * a + co[1] * b + co[2] + lift
    ph = [rs.uniform(0, 6.28) for _ in range(5)]
    sd = rs.randint(0, 9999)

    def base(px, py, a, b):
        w = heap.at(px, py)
        wb = heap.at(px, py, HB)
        # torba alttaki tümseğe yumuşakça uyar: sert kırpma bezde kâğıt gibi keskin kırık bırakıyordu
        q = (wb - pl(a, b)) * press
        return pl(a, b) + np.where(q < 0, -droop * np.tanh(-q / max(droop, 1e-4)), 0.05 * np.tanh(q / 0.05)), w
    HB = heap.H.copy(); HB[wi] = B

    U, T = np.meshgrid(np.sin(np.linspace(-1, 1, nu) * math.pi / 2) * 0.4 + np.linspace(-1, 1, nu) * 0.6, np.linspace(0, 2 * np.pi, nt), indexing="ij")
    ca, sa = np.cos(T), np.sin(T)
    q = 2.7
    sq = (np.abs(ca) ** q + np.abs(sa) ** q) ** (-1 / q)
    vy, vz = ca * sq, sa * sq
    aU = np.abs(U)
    # dolu çuvalın köşeleri yuvarlaktır; boşaldıkça dikişli ağız düzleşir
    wf = 0.90 + 0.10 * np.clip(1 - aU ** 2, 0, 1) - (0.10 + 0.24 * np.clip(full, 0, 1)) * smooth(0.70, 1.0, aU) ** 1.6
    n1 = fbm(U * 1.7 + ph[0], vy * 1.2 + (vz > 0) * 4 + ph[1], 1.6, 4, sd) - 0.5
    n2 = fbm(U * 4 + ph[1], T * 1.6, 1.5, 3, sd + 3) - 0.5
    # buruşukluk: dikişli uçtan ve köşelerden ışınsal kıvrımlar, yanlarda enine kırışık
    ends = smooth(0.35, 0.95, aU)
    fold = np.sin(vy * (9 + 3 * math.sin(ph[2])) + n1 * 7 + ph[2] + np.sign(U) * 1.7) * ends * 0.105
    side = np.sin(U * 15 + n2 * 6 + ph[3]) * np.abs(vy) ** 3 * (1 - ends) * 0.055
    slack = (1.15 - full) * 0.35 * np.sin(U * 6 + vy * 4 + n1 * 9 + ph[4])
    n3 = fbm(U * 7 + ph[3], vy * 5 + (vz > 0) * 3 + ph[4], 1.4, 4, sd + 9) - 0.5
    wr = fold + side + n1 * 0.28 + n2 * 0.12 + n3 * 0.13 + slack * 0.5
    lx = U * L / 2 * (1 + 0.035 * np.abs(vy) ** 4) + n1 * 0.02
    ly = vy * W / 2 * wf * (1 + 0.30 * wr * (1 - 0.6 * np.abs(vz)))
    e = np.clip(1 - aU ** 3.6, 0, 1) ** 0.54
    thick = H * (0.12 + 0.88 * e) * (1 + wr * 1.15 * ((vz > 0) | free))
    px, py = x + lx * c - ly * s, y + lx * s + ly * c
    b0, hw = base(px, py, lx, ly)
    t = 0.5 + 0.5 * vz
    Z = (b0 - 0.012) * (1 - t) + (b0 + thick) * t if not free else 0.62 * thick * vz - 0.035 * U ** 2
    for k in (0, -1):            # iki uç kapalı: ağız kenarı kendi ortasına dikilir, içi görünmez
        zc = Z[k].mean()
        Z[k] = zc + (Z[k] - zc) * 0.25
    idx = np.arange(U.size).reshape(U.shape)
    F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    o = raw_mesh("bag", np.stack([px, py, Z], -1).reshape(-1, 3), F, mat, coll, True)
    at = o.data.attributes.new("bag", "FLOAT_COLOR", "POINT")
    cav = np.clip(0.5 - wr * 2.2, 0, 1)
    A4 = np.stack([U * 0.5 + 0.5, cav, vy * 0.5 + 0.5, np.ones(U.shape)], -1).reshape(-1).astype(np.float32)
    at.data.foreach_set("color", A4)
    # alanı yükselt
    top = _bag_top(np.clip(u, -1, 1), np.clip(v, -1, 1), H, full)
    P_ = pl(lx0, ly0)
    b1 = np.clip(P_ * (1 - press) + B * press, P_ - droop, P_ + 0.05)
    new = np.where(ins, np.maximum(heap.H[wi], b1 + top), heap.H[wi])
    heap.H[wi] = new
    return o


BAG_COLS = [(0.300, 0.236, 0.150), (0.262, 0.210, 0.138), (0.225, 0.186, 0.128), (0.335, 0.280, 0.196), (0.205, 0.196, 0.140), (0.165, 0.160, 0.112), (0.350, 0.325, 0.270)]


def mat_bag_real(name="sk_bag"):
    """Eskimiş çuval: örgü, nem ve çamur lekesi, kıvrım diplerinde kir, üstte toz, dikişli ağız; renk nesneden."""
    b = MB(name)
    pos = b.node("ShaderNodeNewGeometry")
    v = pos.outputs["Position"]
    oi = b.objinfo()
    ofs = b.node("ShaderNodeVectorMath", operation="ADD")
    cm = b.node("ShaderNodeCombineXYZ")
    for i, k in enumerate((13.7, 7.9, 3.3)):
        b.link(b.math("MULTIPLY", oi.outputs["Random"], k), cm.inputs[i])
    b.link(v, ofs.inputs[0]); b.link(cm.outputs[0], ofs.inputs[1]); vo = ofs.outputs[0]
    at = b.node("ShaderNodeAttribute"); at.attribute_name = "bag"
    sp = b.node("ShaderNodeSeparateColor"); b.link(at.outputs["Color"], sp.inputs[0])
    T = _tex_layer(b, vo, "hessian_380", 0.42, (1, 1, 1))
    bw = b.node("ShaderNodeRGBToBW"); b.link(T["col"], bw.inputs[0])
    weave = b.node("ShaderNodeMapRange", i_From_Min=0.1, i_From_Max=0.5, i_To_Min=0.62, i_To_Max=1.3); b.link(bw.outputs[0], weave.inputs[0])
    col = b.mix(1.0, oi.outputs["Color"], weave.outputs[0]); col.node.blend_type = "MULTIPLY"
    # güneş solgunluğu ve su lekeleri: halkalı kenarlı geniş bölgeler
    n = b.noise(vo, 5.0, 5, 0.6)
    st = b.ramp(n, [(0.40, (1.12, 1.1, 1.08)), (0.50, (0.86, 0.84, 0.82)), (0.53, (0.56, 0.52, 0.47)), (0.62, (0.72, 0.69, 0.64)), (0.75, (0.62, 0.57, 0.50))])
    col = b.mix(0.85, col, st); col.node.blend_type = "MULTIPLY"
    # çamur: kıvrım dipleri + gürültü
    mu = b.node("ShaderNodeMapRange", i_From_Min=0.62, i_From_Max=0.95)
    b.link(b.math("ADD", b.math("MULTIPLY", sp.outputs[1], 0.55), b.math("MULTIPLY", b.noise(vo, 9.0, 5, 0.65), 0.75)), mu.inputs[0])
    col = b.mix(b.math("MULTIPLY", mu.outputs[0], 0.85), col, (0.060, 0.047, 0.034))
    # örtüşme diplerinde kir (ortam kapanması)
    ao = b.node("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.11; ao.samples = 6
    k = b.node("ShaderNodeMapRange", i_From_Min=0.35, i_From_Max=0.9, i_To_Min=0.30, i_To_Max=1.0); b.link(ao.outputs["AO"], k.inputs[0])
    col = b.mix(1.0, col, k.outputs[0]); col.node.blend_type = "MULTIPLY"
    # üste çökmüş toz
    nz = b.node("ShaderNodeSeparateXYZ"); b.link(pos.outputs["Normal"], nz.inputs[0])
    du = b.node("ShaderNodeMapRange", i_From_Min=0.62, i_From_Max=1.0); b.link(nz.outputs[2], du.inputs[0])
    col = b.mix(b.math("MULTIPLY", b.math("MULTIPLY", du.outputs[0], b.noise(vo, 3.0, 5, 0.6)), 0.55), col, (0.235, 0.205, 0.165))
    # ağız dikişi: koyu, kesik ipek çizgi; ucu solgun
    he = b.node("ShaderNodeMapRange", i_From_Min=0.945, i_From_Max=0.965); b.link(sp.outputs[0], he.inputs[0])
    sl = b.math("COMPARE", sp.outputs[0], 0.935); sl.node.inputs[2].default_value = 0.011
    col = b.mix(b.math("MULTIPLY", sl, 0.75), col, (0.03, 0.025, 0.02))
    col = b.mix(b.math("MULTIPLY", he.outputs[0], 0.35), col, (0.36, 0.31, 0.23))
    b.set("Base Color", col); b.set("Roughness", 0.95)
    try:
        b.set("Specular IOR Level", 0.15)
    except Exception:
        pass
    b.bump(b.math("ADD", b.math("MULTIPLY", T["h"], 0.7), b.math("MULTIPLY", b.noise(vo, 34.0, 4, 0.6), 0.8)), 0.55, 0.008)
    return b.mat


_BM = {}


def bag_mat():
    if "m" not in _BM:
        _BM["m"] = mat_bag_real()
    return _BM["m"]


def put_bag(heap, x, y, rz, rs, coll, tone=None, **kw):
    o = bag(heap, x, y, rz, rs, bag_mat(), coll, **kw)
    if o is not None:
        c = tone or rs.choices(BAG_COLS, (5, 5, 4, 2.5, 2.5, 1.6, 1.1))[0]
        k = rs.uniform(0.78, 1.12)
        o.color = (c[0] * k, c[1] * k, c[2] * k, 1)
    return o


# ------------------------------------------------------------------ toz ve kir: her malzemenin üstüne
def dusty(mat, dust=0.55, sat=0.62, val=0.8, ao_k=0.6, dcol=(0.205, 0.172, 0.132), scale=2.4):
    """Malzemeyi ortamın kirine bular: doygunluğu düşür, yukarı bakan yüzlere toz/toprak çöker, köşelerde is ve kir."""
    if mat is None or mat.get("dusty") or not mat.use_nodes:
        return mat
    nt = mat.node_tree
    bs = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if bs is None:
        return mat
    mat["dusty"] = 1
    N = lambda t, **k: _node(nt, t, **k)
    inp = bs.inputs["Base Color"]
    if inp.is_linked:
        src = inp.links[0].from_socket
    else:
        r = N("ShaderNodeRGB"); r.outputs[0].default_value = tuple(inp.default_value); src = r.outputs[0]
    hs = N("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; hs.inputs["Value"].default_value = val
    nt.links.new(src, hs.inputs["Color"])
    # solmuş kırmızı pembeye değil pasa dönsün: gri tonlar yerinde kalır, renkli olan ısınır
    hb = N("ShaderNodeSeparateColor"); nt.links.new(hs.outputs[0], hb.inputs[0])
    df = N("ShaderNodeMath"); df.operation = "SUBTRACT"; nt.links.new(hb.outputs[0], df.inputs[0]); nt.links.new(hb.outputs[1], df.inputs[1])
    dm = N("ShaderNodeMapRange"); dm.inputs[1].default_value = 0.0; dm.inputs[2].default_value = 0.16; nt.links.new(df.outputs[0], dm.inputs[0])
    tn = N("ShaderNodeMix"); tn.data_type = "RGBA"; tn.blend_type = "MULTIPLY"; tn.inputs[7].default_value = (0.66, 0.56, 0.36, 1)
    nt.links.new(dm.outputs[0], tn.inputs[0]); nt.links.new(hs.outputs[0], tn.inputs[6])
    geo = N("ShaderNodeNewGeometry")
    sep = N("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 8.0; nz.inputs["Roughness"].default_value = 0.68
    nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
    m1 = N("ShaderNodeMapRange"); m1.inputs[1].default_value = 0.25; m1.inputs[2].default_value = 0.95; nt.links.new(sep.outputs[2], m1.inputs[0])
    m2 = N("ShaderNodeMapRange"); m2.inputs[1].default_value = 0.36; m2.inputs[2].default_value = 0.62; nt.links.new(nz.outputs["Fac"], m2.inputs[0])
    mu = N("ShaderNodeMath"); mu.operation = "MULTIPLY"; nt.links.new(m1.outputs[0], mu.inputs[0]); nt.links.new(m2.outputs[0], mu.inputs[1])
    # her yüzde ince kir: lekeli
    m3 = N("ShaderNodeMapRange"); m3.inputs[1].default_value = 0.5; m3.inputs[2].default_value = 0.8; m3.inputs[4].default_value = 0.45; nt.links.new(nz.outputs["Fac"], m3.inputs[0])
    mxm = N("ShaderNodeMath"); mxm.operation = "MAXIMUM"; nt.links.new(mu.outputs[0], mxm.inputs[0]); nt.links.new(m3.outputs[0], mxm.inputs[1])
    amt = N("ShaderNodeMath"); amt.operation = "MULTIPLY"; amt.inputs[1].default_value = dust; nt.links.new(mxm.outputs[0], amt.inputs[0])
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[7].default_value = (*dcol, 1)
    nt.links.new(amt.outputs[0], mx.inputs[0]); nt.links.new(tn.outputs[2], mx.inputs[6])
    ao = N("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.13; ao.samples = 5
    ar = N("ShaderNodeMapRange"); ar.inputs[1].default_value = 0.3; ar.inputs[2].default_value = 0.85; ar.inputs[3].default_value = 1.0 - ao_k; nt.links.new(ao.outputs["AO"], ar.inputs[0])
    ml = N("ShaderNodeMix"); ml.data_type = "RGBA"; ml.blend_type = "MULTIPLY"; ml.inputs[0].default_value = 1.0
    nt.links.new(mx.outputs[2], ml.inputs[6]); nt.links.new(ar.outputs[0], ml.inputs[7])
    nt.links.new(ml.outputs[2], inp)
    # toz mat durur
    ri = bs.inputs["Roughness"]
    rm = N("ShaderNodeMix"); rm.data_type = "FLOAT"; nt.links.new(amt.outputs[0], rm.inputs[0]); rm.inputs[3].default_value = 0.95
    if ri.is_linked:
        nt.links.new(ri.links[0].from_socket, rm.inputs[2])
    else:
        rm.inputs[2].default_value = ri.default_value
    nt.links.new(rm.outputs[0], ri)
    return mat


def _node(nt, t):
    return nt.nodes.new(t)


def dusty_objs(objs, **kw):
    seen = set()
    for o in objs:
        src = [o] if o.type != "EMPTY" else (list(o.instance_collection.all_objects) if o.instance_collection else [])
        for q in src:
            for ms in getattr(q, "material_slots", []):
                if ms.material and ms.material.name not in seen:
                    seen.add(ms.material.name); dusty(ms.material, **kw)


# ------------------------------------------------------------------ katı cisim fiziği
class Physics:
    """Bullet ile gerçek yığma/devrilme. Cisimler tek ağa indirgenir (dış kabuk); sonuç dünya matrisleridir."""
    def __init__(self):
        if sc.rigidbody_world is None:
            bpy.ops.rigidbody.world_add()
        self.c = bpy.data.collections.new("rigid"); col.children.link(self.c)
        sc.rigidbody_world.collection = self.c
        sc.rigidbody_world.substeps_per_frame = 8; sc.rigidbody_world.solver_iterations = 14
        self.items = []

    def add(self, o, mass=10.0, passive=False, shape="CONVEX_HULL", friction=0.85, bounce=0.02, margin=0.0):
        if o.name not in self.c.objects:
            self.c.objects.link(o)
        r = o.rigid_body
        r.type = "PASSIVE" if passive else "ACTIVE"
        r.collision_shape = shape; r.mass = mass; r.friction = friction; r.restitution = bounce
        r.use_margin = True; r.collision_margin = margin
        r.linear_damping = 0.12; r.angular_damping = 0.3
        self.items.append(o)
        return o

    def run(self, frames=140):
        pc = sc.rigidbody_world.point_cache
        pc.frame_start = 1; pc.frame_end = frames + 1
        sc.frame_set(1)
        t0 = time.time(); calm = 0; last = None
        for f in range(1, frames + 2):
            sc.frame_set(f)
            if f in (1, 2, 5, 10, 30, 60):
                print("  kare", f, "%.1fs" % (time.time() - t0), len(bpy.data.objects), flush=True)
            if f % 10 == 0:            # her şey durduysa bitir
                dg = bpy.context.evaluated_depsgraph_get()
                now = np.array([o.evaluated_get(dg).matrix_world.translation for o in self.items if o.rigid_body.type == "ACTIVE"])
                calm = calm + 1 if last is not None and len(now) and np.percentile(np.abs(now - last).max(1), 97) < 0.004 else 0
                last = now
                if calm >= 2:
                    break
        print("fizik: %d cisim, %d kare, %.1fs" % (sum(o.rigid_body.type == "ACTIVE" for o in self.items), f, time.time() - t0), flush=True)
        dg = bpy.context.evaluated_depsgraph_get()
        out = {o.name: o.evaluated_get(dg).matrix_world.copy() for o in self.items if o.rigid_body.type == "ACTIVE"}
        return out

    def close(self):
        for o in list(self.c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(self.c)
        self.items = []
        sc.frame_set(1)


# ------------------------------------------------------------------ garın torba işleri (ruinkit'teki eski kabarık torbaların yerine)
def sandbag_wall(x, y, z, length, layers, rz, mats=None, seed=1, coll=None, sag=0.0):
    """Örgülü torba duvar: bir sıra enine, bir sıra çift boyuna. (x, y) orta; tepe yüksekliği layers * 0.155 m."""
    rs = random.Random(seed)
    top = layers * 0.155
    c, s = math.cos(rz), math.sin(rz)
    r = length / 2 + 0.6
    ex, ey = abs(c) * r + abs(s) * 0.7, abs(s) * r + abs(c) * 0.7
    h = Heap(x - ex, x + ex, y - ey, y + ey, 0.02, z)
    row = 0
    cl = coll or props_coll
    while row < 14:
        mid = float(np.median(h.at(x + c * np.linspace(-0.3, 0.3, 9) * length, y + s * np.linspace(-0.3, 0.3, 9) * length)))
        if mid - z > top - 0.05:
            break
        L_ = length - 0.05 * row
        if row % 2 == 0 and layers > 2:
            t = -L_ / 2 + 0.14
            while t < L_ / 2 - 0.06:
                put_bag(h, x + c * t + rs.uniform(-0.015, 0.015), y + s * t + rs.uniform(-0.015, 0.015), rz + math.pi / 2 + rs.uniform(-0.09, 0.09) + (math.pi if rs.random() < 0.5 else 0), rs, cl, L=0.43)
                t += 0.275 * rs.uniform(0.94, 1.05)
        else:
            for off in ((-0.115, 0.115) if layers > 2 else (0.0,)):
                t = -L_ / 2 + 0.22 - (0.18 if row % 4 == 1 else 0.0) * rs.random()
                while t < L_ / 2 - 0.12:
                    put_bag(h, x + c * t - s * off, y + s * t + c * off, rz + rs.uniform(-0.09, 0.09), rs, cl, L=0.46, W=0.255)
                    t += 0.455 * rs.uniform(0.95, 1.05)
        row += 1
    if rs.random() < 0.8:                    # dibinde yana kaymış bir torba
        t = rs.choice((-1, 1)) * (length / 2 + 0.12)
        put_bag(h, x + c * t, y + s * t, rs.uniform(0, 3), rs, cl, full=rs.uniform(0.5, 0.9), press=0.6, droop=0.1)


def sandbag_ring(x, y, z, r, a0, a1, layers, mats=None, seed=1, coll=None):
    """Çember mevzi: teğet boyunca örülmüş torbalar, dışta dibi genişleten ikinci sıra."""
    rs = random.Random(seed)
    cl = coll or props_coll
    R_ = r + 0.75
    h = Heap(x - R_, x + R_, y - R_, y + R_, 0.02, z)
    A0, A1 = math.radians(a0), math.radians(a1)
    top = layers * 0.155
    row = 0
    while row < 12:
        am = np.linspace(A0 + 0.3, A1 - 0.3, 24)
        if float(np.median(h.at(x + np.cos(am) * r, y + np.sin(am) * r))) - z > top - 0.05:
            break
        for rr in ((r + 0.24, r) if row < 2 else (r - 0.02 * (row - 2),)):
            st = 0.45 / rr
            a = A0 + st * (0.5 + 0.5 * (row % 2)) + rs.uniform(-0.05, 0.05)
            while a < A1 - st * 0.35:
                put_bag(h, x + math.cos(a) * rr + rs.uniform(-0.015, 0.015), y + math.sin(a) * rr + rs.uniform(-0.015, 0.015), a + math.pi / 2 + rs.uniform(-0.10, 0.10), rs, cl, L=0.47, W=0.28)
                a += st * rs.uniform(0.95, 1.05)
        row += 1
    for k in range(3):
        a = rs.uniform(A0, A1)
        put_bag(h, x + math.cos(a) * (r + 0.5), y + math.sin(a) * (r + 0.5), rs.uniform(0, 3), rs, cl, full=rs.uniform(0.4, 0.9), press=0.6, droop=0.1)


def sandbag(x, y, z, rz, mats=None, rs=None, coll=None):
    h = Heap(x - 0.5, x + 0.5, y - 0.5, y + 0.5, 0.02, z)
    return put_bag(h, x, y, rz, rs or random.Random(1), coll or props_coll, L=0.46, W=0.27)
