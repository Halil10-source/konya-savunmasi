"""Gerçek moloz: kırık beton, tuğla, delikli tuğla, döşeme parçası ve tahta katı cisim fiziğiyle düşüp yığılır; aralarını
kırıntı ve toz doldurur. Yığınların yerleşimi heaps/ altında saklanır (aynı tohum yeniden hesaplanmaz).
Ölçüler metre, yerel eksen (x, y, z); Blender'da y ters."""
import bpy, bmesh, json, math, os, random
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector, Matrix, Quaternion
from common import *
import common
from common import _tex_layer
from ruinkit import fbm, raw_mesh, tube
import siperkit

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "heaps")


# ------------------------------------------------------------------ dokular
def _tone(b):
    return b.node("ShaderNodeObjectInfo").outputs["Color"]


def _vec(b):
    """Dönen parçayla dönen doku koordinatı; her parça dokunun başka yerini alır."""
    v = b.node("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
    b.link(b.node("ShaderNodeObjectInfo").outputs["Random"], v.inputs[0]); v.inputs[1].default_value = (37.0, 19.0, 53.0)
    b.link(b.node("ShaderNodeTexCoord").outputs["Object"], v.inputs[2])
    return v.outputs[0]


def _finish(b, col, rough, h, bump=0.6, dist=0.008, dust=0.42):
    b.set("Base Color", col); b.set("Roughness", rough); b.bump(h, bump, dist)
    siperkit.dusty(b.mat, dust=dust, sat=1.0, val=1.0, ao_k=0.62, dcol=(0.235, 0.205, 0.165), scale=5.0)
    return b.mat


def _mul(b, a, c):
    o = b.mix(1.0, a, c); o.node.blend_type = "MULTIPLY"
    return o


def _desat(b, c, s, v=1.0):
    hs = b.node("ShaderNodeHueSaturation", i_Saturation=s, i_Value=v); b.link(c, hs.inputs["Color"])
    return hs.outputs[0]


def mat_conc():
    if "rk_conc" in bpy.data.materials:
        return bpy.data.materials["rk_conc"]
    b = MB("rk_conc"); v = _vec(b)
    A = _tex_layer(b, v, "concrete_wall_008", 1.7, (1, 1, 1), 0.2)
    B = _tex_layer(b, v, "concrete_debris", 0.55, (1, 1, 1), 0.7)
    k = b.node("ShaderNodeAttribute", attribute_name="brk").outputs["Fac"]
    k = b.math("MINIMUM", b.math("MAXIMUM", b.math("ADD", b.math("MULTIPLY", b.math("SUBTRACT", k, 0.5), 3.0), b.noise(v, 14.0, 4)), 0.0), 1.0)
    ca = _mul(b, _desat(b, A["col"], 0.25, 1.05), b.ramp(b.noise(v, 3.5, 6, 0.65), [(0.3, (0.62, 0.6, 0.57)), (0.7, (1.0, 0.98, 0.95))]))
    # çakıllı kırık yüz: taneler açık/koyu
    vo = b.node("ShaderNodeTexVoronoi", i_Scale=42.0); b.link(v, vo.inputs["Vector"])
    sep = b.node("ShaderNodeSeparateColor"); b.link(vo.outputs["Color"], sep.inputs[0])
    ag = b.ramp(sep.outputs[0], [(0.0, (0.50, 0.47, 0.43)), (0.55, (0.92, 0.89, 0.84)), (0.9, (1.25, 1.18, 1.08))])
    cb = _mul(b, _desat(b, B["col"], 0.4, 1.0), ag)
    col = _mul(b, b.mix(k, ca, cb), _tone(b))
    h = b.math("ADD", b.math("MULTIPLY", A["h"], 0.25), b.math("MULTIPLY", k, b.math("SUBTRACT", b.math("MULTIPLY", B["h"], 0.8), b.math("MULTIPLY", vo.outputs["Distance"], 0.8))))
    return _finish(b, col, 0.93, h, 0.75)


def mat_brick():
    if "rk_brick" in bpy.data.materials:
        return bpy.data.materials["rk_brick"]
    b = MB("rk_brick"); v = _vec(b)
    T = _tex_layer(b, v, "sandstone_cracks", 0.5, (1, 1, 1), 0.3)
    n = b.noise(v, 9.0, 7, 0.68)
    clay = _mul(b, _tone(b), b.ramp(n, [(0.28, (0.55, 0.50, 0.47)), (0.5, (1.0, 1.0, 1.0)), (0.74, (1.32, 1.28, 1.2))]))
    clay = _mul(b, clay, _desat(b, T["col"], 0.1, 1.55))
    # harç artığı ve is
    m1 = b.node("ShaderNodeMapRange", i_From_Min=0.56, i_From_Max=0.63); b.link(b.noise(v, 5.5, 6, 0.6), m1.inputs[0])
    col = b.mix(b.math("MULTIPLY", m1.outputs[0], 0.85), clay, (0.33, 0.305, 0.265))
    m2 = b.node("ShaderNodeMapRange", i_From_Min=0.6, i_From_Max=0.72); b.link(b.noise(v, 2.6, 5, 0.6), m2.inputs[0])
    col = b.mix(b.math("MULTIPLY", m2.outputs[0], 0.7), col, (0.045, 0.038, 0.034))
    h = b.math("ADD", b.math("MULTIPLY", T["h"], 0.5), b.math("ADD", b.math("MULTIPLY", n, 0.6), b.math("MULTIPLY", m1.outputs[0], 0.35)))
    return _finish(b, col, 0.95, h, 0.7, 0.006, 0.34)


def mat_plaster(name="rk_plaster"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    b = MB(name); v = _vec(b)
    T = _tex_layer(b, v, "grey_plaster_02", 1.1, (1, 1, 1), 0.1)
    col = _mul(b, _desat(b, T["col"], 0.5, 1.25), _tone(b))
    n = b.noise(v, 3.2, 7, 0.68)
    col = _mul(b, col, b.ramp(n, [(0.3, (0.50, 0.46, 0.41)), (0.5, (0.86, 0.83, 0.79)), (0.7, (1.12, 1.1, 1.06))]))
    st = b.node("ShaderNodeMapping"); st.inputs["Scale"].default_value = (7.0, 7.0, 0.55); b.link(v, st.inputs[0])       # yukarıdan akan kir izleri
    sm = b.node("ShaderNodeMapRange", i_From_Min=0.52, i_From_Max=0.68); b.link(b.noise(st.outputs[0], 1.0, 5, 0.6), sm.inputs[0])
    col = b.mix(b.math("MULTIPLY", sm.outputs[0], 0.55), col, (0.075, 0.066, 0.054))
    wp = b.node("ShaderNodeVectorMath", operation="MULTIPLY_ADD"); nn = b.node("ShaderNodeTexNoise", i_Scale=7.0, i_Detail=5.0); b.link(v, nn.inputs["Vector"])
    b.link(nn.outputs["Color"], wp.inputs[0]); wp.inputs[1].default_value = (0.16,) * 3; b.link(v, wp.inputs[2])
    vo = b.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=3.1); b.link(wp.outputs[0], vo.inputs["Vector"])
    ck = b.node("ShaderNodeMapRange", i_From_Min=0.012, i_From_Max=0.0); b.link(vo.outputs[0], ck.inputs[0])
    ck = b.math("MULTIPLY", ck.outputs[0], b.ramp(b.noise(v, 1.4, 4), [(0.48, (0, 0, 0)), (0.56, (1, 1, 1))]))
    col = b.mix(b.math("MULTIPLY", ck, 0.85), col, (0.02, 0.018, 0.016))
    h = b.math("SUBTRACT", b.math("ADD", T["h"], b.math("MULTIPLY", b.noise(v, 30.0, 4), 0.5)), ck)
    return _finish(b, col, 0.94, h, 0.6, 0.006, 0.4)


def mat_wood():
    if "rk_wood" in bpy.data.materials:
        return bpy.data.materials["rk_wood"]
    b = MB("rk_wood"); v = _vec(b)
    mp = b.node("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.25, 1.0, 1.0); b.link(v, mp.inputs[0])
    T = _tex_layer(b, v, "weathered_planks", 0.9, (1, 1, 1), 0.0)
    g = b.noise(mp.outputs[0], 38.0, 5, 0.7)
    col = _mul(b, _mul(b, _desat(b, T["col"], 0.55, 0.9), b.ramp(g, [(0.3, (0.5, 0.47, 0.44)), (0.65, (1.05, 1.0, 0.95))])), _tone(b))
    return _finish(b, col, 0.9, g, 0.6, 0.004, 0.4)


def mat_rebar():
    if "rk_rebar" in bpy.data.materials:
        return bpy.data.materials["rk_rebar"]
    b = MB("rk_rebar"); p = b.pos()
    col = b.ramp(b.noise(p, 18.0, 5, 0.65), [(0.32, (0.040, 0.026, 0.019)), (0.52, (0.095, 0.052, 0.031)), (0.72, (0.165, 0.088, 0.048))])
    b.set("Base Color", col); b.set("Roughness", 0.88); b.set("Metallic", 0.12); b.bump(b.noise(p, 90.0, 3), 0.5, 0.003)
    return b.mat


def mat_dust():
    """Yığının kırıntı ve toz dolgusu."""
    if "rk_dust" in bpy.data.materials:
        return bpy.data.materials["rk_dust"]
    b = MB("rk_dust"); v = common._obj_vec(b)
    A = _tex_layer(b, v, "concrete_debris", 0.9, (1, 1, 1), 0.3)
    G = _tex_layer(b, v, "rubble", 1.1, (1, 1, 1), 1.1)
    mr = b.node("ShaderNodeMapRange", i_From_Min=0.44, i_From_Max=0.6); b.link(b.noise(v, 2.2, 6, 0.65), mr.inputs[0])
    col = b.mix(mr.outputs[0], _desat(b, A["col"], 0.45, 0.62), _desat(b, G["col"], 0.35, 0.52))
    col = _mul(b, col, b.ramp(b.noise(v, 7.0, 6, 0.7), [(0.3, (0.5, 0.45, 0.39)), (0.7, (1.05, 0.98, 0.88))]))
    h = b.math("ADD", b.math("ADD", A["h"], b.math("MULTIPLY", G["h"], b.math("MULTIPLY", mr.outputs[0], 1.4))), b.math("MULTIPLY", b.noise(v, 45.0, 4, 0.7), 0.8))
    b.set("Base Color", col); b.set("Roughness", 0.96); b.bump(h, 0.9, 0.02)
    ao = b.node("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.14; ao.samples = 5
    ar = b.node("ShaderNodeMapRange", i_From_Min=0.25, i_From_Max=0.85, i_To_Min=0.32); b.link(ao.outputs["AO"], ar.inputs[0])
    b.set("Base Color", _mul(b, col, ar.outputs[0]))
    return b.mat


def mat_crumb():
    """Kırıntı: renk köşede (tone)."""
    if "rk_crumb" in bpy.data.materials:
        return bpy.data.materials["rk_crumb"]
    b = MB("rk_crumb"); v = b.pos()
    tn = b.node("ShaderNodeAttribute", attribute_name="tone").outputs["Color"]
    col = _mul(b, tn, b.ramp(b.noise(v, 60.0, 4, 0.7), [(0.3, (0.62, 0.6, 0.57)), (0.7, (1.2, 1.18, 1.14))]))
    return _finish(b, col, 0.95, b.noise(v, 110.0, 3), 0.5, 0.003, 0.35)


# ------------------------------------------------------------------ parça kalıpları
_ICO = {}


def _ico(sub):
    if sub not in _ICO:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        bm.verts.ensure_lookup_table()
        _ICO[sub] = (np.array([v.co[:] for v in bm.verts]), np.array([[q.index for q in f.verts] for f in bm.faces]))
        bm.free()
    return _ICO[sub]


def _noise3(P, scale, seed, octv=4, gain=0.55):
    """Üç düzlemin değer gürültüsünden ucuz 3B pürüz (-0.5..0.5)."""
    return (fbm(P[:, 0] + 3.1 * seed, P[:, 1] - P[:, 2] * 0.61, scale, octv, seed, gain) + fbm(P[:, 1] + 1.7 * seed, P[:, 2] + P[:, 0] * 0.53, scale, octv, seed + 7, gain)
            + fbm(P[:, 2] - 2.3 * seed, P[:, 0] - P[:, 1] * 0.47, scale, octv, seed + 13, gain)) / 3.0 - 0.5


def poly_piece(name, half, cuts, seed, mat, sub=5, rough=0.02, wear=0.006, flat=(1, 1, 1), p=80.0):
    """Kırık köşeli parça: kutu yarı ölçüleri half; cuts: kırık düzlemleri [(normal, uzaklık)]. flat: hangi eksen yüzleri düz
    (kalıptan çıkmış) kalır; diğerleri çakıllı kırıktır. Yüzey ışınla çokyüzlüye oturtulur, sonra pürüzlenir."""
    D, F = _ico(sub)
    N, d, brk = [], [], []
    for ax in range(3):
        for s in (-1, 1):
            n = np.zeros(3); n[ax] = s; N.append(n); d.append(half[ax]); brk.append(0.0 if flat[ax] else 1.0)
    for (n, q) in cuts:
        n = np.asarray(n, float); N.append(n / np.linalg.norm(n)); d.append(q); brk.append(1.0)
    N, d, brk = np.array(N), np.array(d), np.array(brk)
    # yönleri kutuya göre ger: uzun parçada köşeler eşit dağılsın
    E = D * np.asarray(half); E /= np.linalg.norm(E, axis=1, keepdims=True)
    q = np.maximum(E @ N.T, 0) / d
    qm = q.max(1); r = 1.0 / (qm * ((q / qm[:, None]) ** p).sum(1) ** (1.0 / p))
    P = E * r[:, None]
    w = (q / qm[:, None]) ** 34; w /= w.sum(1, keepdims=True)
    k = w @ brk
    nn = w @ N; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
    edge = 1 - (w ** 2).sum(1)                                             # köşeye yakınlık
    L = float(max(half))
    n1 = _noise3(P, 2.6 / L, seed); n2 = _noise3(P, 22.0, seed + 31); n3 = _noise3(P, 6.0 / L, seed + 77, 3)
    off = k * rough * (2.8 * n1 + 1.9 * n2) + (1 - k) * 0.10 * rough * n2 - edge * wear * (0.5 + 16.0 * np.clip(n3 - 0.02, 0, 1))
    P = P + nn * off[:, None]
    me = bpy.data.meshes.new(name)
    me.from_pydata(P.tolist(), [], F.tolist())
    me.attributes.new("brk", "FLOAT", "POINT").data.foreach_set("value", k.astype(np.float32))
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(mat); me.use_fake_user = True
    return me


def hollow_piece(name, seed, mat):
    """Delikli yığma tuğlası (19 x 13 x 19 cm), ucu kırık."""
    rs = np.random.RandomState(seed)
    bm = bmesh.new()
    X, Y, Z, t = 0.19, 0.135, 0.185, 0.011
    L = X * rs.uniform(0.45, 1.0)
    walls = [(0, y, Y / 2, 0) for y in ()]
    ys, zs = (0.0, Y / 2 - t / 2, Y - t), tuple(np.linspace(0, Z - t, 5))
    for y in ys:
        walls.append((y, 0.0, t, Z))
    for z in zs:
        walls.append((0.0, z, Y, t))
    for (y, z, dy, dz) in walls:
        r = bmesh.ops.create_cube(bm, size=1.0)
        e = L * rs.uniform(0.82, 1.0)
        for v in r["verts"]:
            v.co = Vector(((v.co.x + 0.5) * e - L / 2, (v.co.y + 0.5) * dy + y - Y / 2, (v.co.z + 0.5) * dz + z - Z / 2))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    P = np.array([v.co[:] for v in bm.verts]); n = _noise3(P, 16.0, seed)
    cut = L / 2 - 0.05 * np.clip(_noise3(P * np.array([0, 1, 1]), 9.0, seed + 5) + 0.45, 0, 1)
    P[:, 0] = np.minimum(P[:, 0], cut); P += n[:, None] * 0.003
    for v, q in zip(bm.verts, P):
        v.co = q
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.attributes.new("brk", "FLOAT", "POINT")
    me.materials.append(mat); me.use_fake_user = True
    return me


def plank_piece(name, seed, mat):
    """Kırık kalas: ucu lif lif ayrılmış."""
    rs = np.random.RandomState(seed)
    L, W, T = rs.uniform(0.8, 1.7), rs.uniform(0.09, 0.15), rs.uniform(0.022, 0.035)
    nx, ny = 40, 14
    u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(-0.5, 0.5, ny + 1), indexing="ij")
    e0, e1 = (fbm(v * W, v * 0 + k, 60.0, 3, seed + k) for k in (0, 1))
    x = -L / 2 + 0.02 * e0 + u * (L - 0.05 - 0.30 * e1 * (rs.random_sample() < 0.75) - 0.02 * e0)
    y = v * W * (1 + 0.05 * np.sin(u * 5 + seed)); bow = 0.02 * (u - 0.5) ** 2 * L * rs.uniform(-1, 1)
    g = (fbm(x * 0.7, y * 14, 6.0, 4, seed + 4) - 0.5) * 0.005
    V = np.concatenate([np.stack([x, y, T / 2 + bow + g], -1).reshape(-1, 3), np.stack([x, y, -T / 2 + bow - g], -1).reshape(-1, 3)])
    n = u.size; id_ = np.arange(n).reshape(u.shape)
    q = lambda I: np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    F = [q(id_), q(id_ + n)[:, ::-1]]
    ring = np.concatenate([id_[:, 0], id_[-1, 1:], id_[::-1, -1][1:], id_[0, ::-1][1:-1]])
    rn = np.roll(ring, -1); F.append(np.stack([ring, ring + n, rn + n, rn], -1))
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], np.concatenate(F).tolist())
    me.validate(); me.materials.append(mat); me.use_fake_user = True
    return me


_P = {}


def _hull(me, sub=60):
    """Fizik için sade dış kabuk."""
    k = "h_" + me.name
    if k not in _P:
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        rs = np.random.RandomState(1); D = rs.normal(size=(sub, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True)
        pts = co[np.unique((co @ D.T).argmax(0))]
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        r = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=list({g for g in r["geom_interior"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
        h = bpy.data.meshes.new(k); bm.to_mesh(h); bm.free(); h.use_fake_user = True
        _P[k] = h
    return _P[k]


def protos():
    if "conc" in _P:
        return _P
    rs = np.random.RandomState(12)
    C, B, S_, W = mat_conc(), mat_brick(), mat_plaster(), mat_wood()

    def cuts(n, half, lo, hi, tilt=0.35):
        out = []
        a0 = rs.uniform(0, 6.28)
        for k in range(n):
            a = a0 + k * 6.283 / n + rs.uniform(-0.45, 0.45)
            v = np.array([math.cos(a), math.sin(a), rs.uniform(-tilt, tilt)])
            ext = abs(v[0]) * half[0] + abs(v[1]) * half[1]
            out.append((v, ext * rs.uniform(lo, hi)))
        return out
    _P["conc"] = []
    for k in range(20):                                       # döşeme/kiriş kırığı: iki yüzü kalıp düzü
        h = (0.13 * rs.uniform(0.8, 1.3), 0.10 * rs.uniform(0.7, 1.2), 0.055 * rs.uniform(0.7, 1.5))
        _P["conc"].append(poly_piece("conc%d" % k, h, cuts(rs.randint(3, 6), h, 0.42, 0.86, 0.6) + [(rs.normal(size=3), h[0] * rs.uniform(0.55, 0.85)) for _ in range(2)], 100 + k, C, 4, 0.014, 0.004, (0, 0, 1)))
    _P["lump"] = []
    for k in range(10):                                       # her yanı kırık topak
        h = (0.09, 0.075 * rs.uniform(0.8, 1.2), 0.06 * rs.uniform(0.8, 1.3))
        cc = cuts(4, h, 0.45, 0.85, 1.2) + [(rs.normal(size=3), rs.uniform(0.04, 0.065)) for _ in range(4)]
        _P["lump"].append(poly_piece("lump%d" % k, h, cc, 200 + k, C, 4, 0.018, 0.004, (0, 0, 0)))
    _P["slab"] = []
    for k in range(8):                                        # iri döşeme parçası
        h = (0.42 * rs.uniform(0.75, 1.25), 0.30 * rs.uniform(0.7, 1.2), 0.07 * rs.uniform(0.85, 1.2))
        _P["slab"].append(poly_piece("slab%d" % k, h, cuts(rs.randint(4, 7), h, 0.45, 0.92, 0.3), 300 + k, C, 5, 0.026, 0.006, (0, 0, 1), 110.0))
    _P["post"] = []
    for k in range(3):                                        # kolon/kiriş kütüğü
        h = (0.44 * rs.uniform(0.7, 1.2), 0.125, 0.125)
        _P["post"].append(poly_piece("post%d" % k, h, [((1, rs.uniform(-0.4, 0.4), rs.uniform(-0.4, 0.4)), h[0] * 0.9), ((-1, rs.uniform(-0.4, 0.4), rs.uniform(-0.4, 0.4)), h[0] * 0.92)], 340 + k, C, 5, 0.03, 0.007, (0, 1, 1), 110.0))
    bh = (0.112, 0.054, 0.031)
    _P["brick"] = [poly_piece("brk%d" % k, bh, [(rs.normal(size=3), rs.uniform(0.105, 0.125)) for _ in range(3)], 400 + k, B, 4, 0.004, 0.0028, (1, 1, 1), 110.0) for k in range(8)]
    _P["half"] = []
    for k in range(12):
        c = rs.uniform(-0.01, 0.055)
        _P["half"].append(poly_piece("hlf%d" % k, bh, [((1, rs.uniform(-0.7, 0.7), rs.uniform(-0.6, 0.6)), max(0.012, c + 0.015))] + [(rs.normal(size=3), rs.uniform(0.07, 0.1)) for _ in range(2)], 440 + k, B, 4, 0.008, 0.003, (1, 1, 1), 110.0))
    _P["hollow"] = [hollow_piece("holl%d" % k, 480 + k, B) for k in range(5)]
    _P["flake"] = []
    for k in range(8):
        h = (0.13, 0.10, 0.010)
        _P["flake"].append(poly_piece("flk%d" % k, h, cuts(6, h, 0.45, 0.95, 0.1), 500 + k, S_, 4, 0.006, 0.002, (0, 0, 1), 90.0))
    _P["plank"] = [plank_piece("rkpl%d" % k, 540 + k, W) for k in range(6)]
    return _P


CLAY = [(0.36, 0.215, 0.155), (0.31, 0.18, 0.135), (0.40, 0.265, 0.195), (0.27, 0.165, 0.13), (0.43, 0.31, 0.225), (0.22, 0.145, 0.12)]     # ateş tuğlası: solgun kırmızıdan boza
GREY = [(1.0, 0.97, 0.92), (0.86, 0.84, 0.80), (0.74, 0.72, 0.69), (1.1, 1.05, 0.97), (0.92, 0.86, 0.77)]
PLAS = [(1.0, 0.95, 0.84), (0.80, 0.86, 0.78), (0.96, 0.84, 0.66), (0.86, 0.86, 0.84)]
WOOD = [(0.85, 0.78, 0.7), (0.6, 0.52, 0.45), (0.4, 0.35, 0.31)]


def tone(kind, rs):
    c = {"brick": CLAY, "half": CLAY, "hollow": CLAY, "flake": PLAS, "plank": WOOD}.get(kind, GREY)
    c = c[int(rs.random_sample() * len(c)) % len(c)]; k = rs.uniform(0.82, 1.16)
    if kind == "hollow":
        c = (c[0] * 1.06, c[1] * 1.22, c[2] * 1.22)
    return tuple(q * k for q in c) + (1.0,)


def piece(kind, rs, p, scale=1.0, euler=None, coll=None, idx=None):
    """Tek parça koyar (merkez p, yerel metre)."""
    L = protos()[kind]
    o = bpy.data.objects.new("rk_" + kind, L[int(rs.random_sample() * len(L)) % len(L) if idx is None else idx])
    link(o, coll or props_coll)
    o.location = (p[0], -p[1], p[2]); o.rotation_euler = euler if euler is not None else tuple(rs.uniform(0, 6.28, 3))
    o.scale = (scale,) * 3; o.color = tone(kind, rs)
    return o


# ------------------------------------------------------------------ kırıntı
def crumbs(name, X, Y, Z, size, tones, rs, coll=None):
    """Binlerce küçük köşeli kırıntı tek ağda."""
    n = len(X)
    if not n:
        return None
    D, F = _ico(1)
    K = []
    for k in range(12):
        N = rs.normal(size=(9, 3)); N /= np.linalg.norm(N, axis=1, keepdims=True); d = rs.uniform(0.5, 1.0, 9)
        q = np.maximum(D @ N.T, 1e-3) / d
        K.append(D / np.maximum(q.max(1), 0.85)[:, None] * np.array([1.0, rs.uniform(0.6, 0.95), rs.uniform(0.4, 0.8)]))
    K = np.array(K)
    a, t1, t2 = rs.uniform(0, 6.28, n), rs.uniform(-0.6, 0.6, n), rs.uniform(-0.6, 0.6, n)
    P = K[rs.randint(0, 12, n)] * size[:, None, None]
    c, s = np.cos(t1)[:, None], np.sin(t1)[:, None]; P = np.stack([P[..., 0], P[..., 1] * c - P[..., 2] * s, P[..., 1] * s + P[..., 2] * c], -1)
    c, s = np.cos(t2)[:, None], np.sin(t2)[:, None]; P = np.stack([P[..., 0] * c + P[..., 2] * s, P[..., 1], -P[..., 0] * s + P[..., 2] * c], -1)
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]; P = np.stack([P[..., 0] * c - P[..., 1] * s, P[..., 0] * s + P[..., 1] * c, P[..., 2]], -1)
    P += np.stack([X, -np.asarray(Y), Z + size * 0.25], -1)[:, None, :]
    V = P.reshape(-1, 3); FF = (F[None] + (np.arange(n) * len(D))[:, None, None]).reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).reshape(-1))
    me.loops.add(FF.size); me.loops.foreach_set("vertex_index", FF.reshape(-1).astype(np.int32))
    me.polygons.add(len(FF)); me.polygons.foreach_set("loop_start", np.arange(0, FF.size, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.attributes.new("tone", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.repeat(tones, len(D), 0).astype(np.float32).reshape(-1))
    me.materials.append(mat_crumb())
    return new_obj(name, me, coll or props_coll)


def crumb_tones(rs, n, brick=0.25):
    G = np.array([(0.42, 0.40, 0.365), (0.33, 0.31, 0.285), (0.5, 0.465, 0.41), (0.24, 0.225, 0.205), (0.38, 0.33, 0.27)]); C = np.array(CLAY)
    t = np.where((rs.random_sample(n) < brick)[:, None], C[rs.randint(0, len(C), n)], G[rs.randint(0, len(G), n)])
    return t * rs.uniform(0.7, 1.2, n)[:, None]


# ------------------------------------------------------------------ yığın
def _pick(rs, mix):
    u = rs.random_sample(); s = 0
    for k, p in mix:
        s += p
        if u < s:
            return k
    return mix[-1][0]


MIX = [("conc", 0.33), ("lump", 0.21), ("brick", 0.09), ("half", 0.19), ("hollow", 0.045), ("flake", 0.07), ("slab", 0.03), ("plank", 0.025), ("post", 0.01)]
MIX_HOUSE = [("conc", 0.27), ("lump", 0.16), ("brick", 0.11), ("half", 0.23), ("hollow", 0.07), ("flake", 0.08), ("slab", 0.035), ("plank", 0.03), ("post", 0.015)]     # çöken ev
MIX_BRICK = [("conc", 0.10), ("lump", 0.10), ("brick", 0.30), ("half", 0.36), ("flake", 0.12), ("plank", 0.02)]


_SEEN = []


def _mine(seed):
    """HEAP_PART="k/n": benzetimler n sürece bölünür, bu süreç yalnız kendi payını hesaplar."""
    q = os.environ.get("HEAP_PART")
    if not q:
        return True
    k, n = (int(t) for t in q.split("/")); _SEEN.append(seed)
    return (len(_SEEN) - 1) % n == k


def heap(x, y, r, h, seed, z=0.0, squash=(1.0, 1.0), planks=4, rebar=3, big=1.0, mix=None, solids=(), dens=1.0, crumb=1.0, cap=1000):
    """(x, y) çevresinde r yarıçaplı, h yüksek moloz. solids: içine/üstüne yığılacağı sabit nesneler (döşeme plakası)."""
    mix = mix or MIX
    rs = np.random.RandomState(seed)
    ex, ey = r * squash[0] * 1.55, r * squash[1] * 1.55
    res = 0.045 if r > 1.2 else 0.03
    X, Y = np.meshgrid(np.arange(-ex, ex, res), np.arange(-ey, ey, res), indexing="ij")
    ang = np.arctan2(Y / squash[1], X / squash[0])
    rad = np.hypot(X / squash[0], Y / squash[1]) / (r * (0.72 + 0.62 * fbm(np.cos(ang) * 1.6 + 5, np.sin(ang) * 1.6 + seed % 7, 1.0, 3, seed)))
    lum = 0.62 + 0.76 * fbm(X, Y, 1.5 / max(r * 0.5, 0.5), 3, seed + 1)
    core = np.clip(1 - rad ** 1.35, 0, 1) ** 1.2 * lum
    Z = h * 0.80 * core + (fbm(X, Y, 3.5, 4, seed + 2) - 0.5) * 0.07 * np.clip(1.5 - rad, 0, 1) + 0.012 * np.clip(1.35 - rad, 0, 1) - 0.05 * np.clip(rad - 0.95, 0, 1.0)
    at = lambda px, py: float(Z[min(X.shape[0] - 1, max(0, int((px + ex) / res))), min(X.shape[1] - 1, max(0, int((py + ey) / res)))])
    id_ = np.arange(X.size).reshape(X.shape)

    def mound(name, keep, zz, mat):
        K_ = keep[:-1, :-1] & keep[1:, :-1] & keep[1:, 1:] & keep[:-1, 1:]
        F = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1)[K_]
        used = np.zeros(X.size, bool); used[F.reshape(-1)] = True; re_ = np.cumsum(used) - 1
        return raw_mesh(name, np.stack([X + x, Y + y, zz + z], -1).reshape(-1, 3)[used], re_[F], mat, props_coll, True)
    # ---- katı cisim: her parça yığının üstüne bırakılır
    os.makedirs(CACHE, exist_ok=True)
    key = "h%d_%d_%d_%d" % (seed, round(r * 100), round(h * 100), round(100 * dens * big))
    fn = os.path.join(CACHE, key + ".json")
    L = protos()
    if (not os.path.exists(fn) or os.environ.get("RESIM")) and _mine(seed):
        area = math.pi * r * r * squash[0] * squash[1]
        n = int(min(cap, 62 * area * dens / big ** 1.6 + 14 * h * area ** 0.5))
        ph = siperkit.Physics(); ph.c.hide_render = True
        gr = raw_mesh("ph_ground", [(x - 9, y - 9, z), (x + 9, y - 9, z), (x + 9, y + 9, z), (x - 9, y + 9, z)], [(0, 1, 2, 3)], mat_dust(), ph.c)
        ph.add(gr, passive=True, shape="MESH", friction=1.0)
        mo = mound("ph_mound", rad < 1.15, np.maximum(Z - 0.03, -0.02), mat_dust()); ph.add(mo, passive=True, shape="MESH", friction=1.0)
        tmp = [gr, mo]
        for s in solids:
            c = s.copy(); c.data = s.data; link(c, ph.c); tmp.append(c)
            bpy.context.view_layer.update(); ph.add(c, passive=True, shape="MESH", friction=1.0)
        # her parça için yeniden ağaç kurmak dakikalar sürüyordu: engellerin ağacı bir kez kurulur
        trees = [BVHTree.FromPolygons([c.matrix_world @ v.co for v in c.data.vertices], [tuple(f.vertices) for f in c.data.polygons]) for c in tmp[2:]]
        rec, used = {}, []
        for k in range(n):
            kind = _pick(rs, mix)
            s = {"conc": 0.42 + 0.95 * rs.random_sample() ** 1.7, "lump": rs.uniform(0.4, 1.0), "slab": rs.uniform(0.6, 1.05), "flake": rs.uniform(0.6, 1.2), "post": rs.uniform(0.7, 1.0)}.get(kind, 1.0)
            if kind in ("conc", "lump", "slab"):
                s *= big
            t = rs.random_sample() ** 0.62 * (0.86 if kind in ("slab", "post") else 1.08); a = rs.uniform(0, 6.283)
            px, py = r * t * math.cos(a) * squash[0], r * t * math.sin(a) * squash[1]
            idx = rs.randint(0, len(L[kind])); me = _hull(L[kind][idx])
            o = bpy.data.objects.new("ph%d" % k, me); link(o, ph.c)
            rr = max(me.vertices[i].co.length for i in range(len(me.vertices))) * s
            zz = max(at(px, py), 0) + 0.10 + rr * 0.6
            for (qx, qy, qz, qr) in used:              # öncekilerin üstünden bırak
                dd = math.hypot(px - qx, py - qy)
                if dd < (qr + rr) * 0.8:
                    zz = max(zz, qz + (qr + rr) * 0.75)
            for bv in trees:
                loc = bv.ray_cast(Vector((x + px, -(y + py), 50.0)), Vector((0, 0, -1)))[0]
                if loc is not None:
                    zz = max(zz, loc.z - z + 0.1 + rr)
            zz = min(zz, max(at(px, py), 0) + 2.6 + 0.004 * k)
            used.append((px, py, zz, rr))
            o.location = (x + px, -(y + py), z + zz)
            o.rotation_euler = (rs.uniform(-0.5, 0.5), rs.uniform(-0.5, 0.5), rs.uniform(0, 6.283)) if kind in ("slab", "plank", "flake", "post") else tuple(rs.uniform(0, 6.283, 3))
            o.scale = (s, s, s)
            ph.add(o, mass=max(0.2, 900 * rr ** 3), friction=0.95, bounce=0.0)
            rec[o.name] = (kind, int(idx), float(s))
        out = ph.run(150)
        J = []
        for nm, M in out.items():
            kind, idx, s = rec[nm]
            p, q, _ = M.decompose()
            if p.z < z - 0.25 or math.hypot(p.x - x, -p.y - y) > r * 2.2:
                continue
            J.append([kind, idx, round(s, 3), round(p.x - x, 4), round(-p.y - y, 4), round(p.z - z, 4)] + [round(t, 4) for t in q])
        ph.close()
        json.dump(J, open(fn, "w"))
    if not os.path.exists(fn):
        return []
    J = json.load(open(fn))
    rs = np.random.RandomState(seed + 5)
    objs = []
    for (kind, idx, s, px, py, pz, *q) in J:
        o = bpy.data.objects.new("rk_" + kind, L[kind][idx]); link(o, props_coll)
        o.location = (x + px, -(y + py), z + pz); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q
        o.scale = (s, s, s); o.color = tone(kind, rs)
        objs.append(o)
        if kind in ("slab", "post") and rebar and rs.random_sample() < 0.75:          # kırık yüzden çıkan demirler
            M = Matrix.LocRotScale(o.location, Quaternion(q), Vector((s, s, s)))
            hx = max(abs(v.co.x) for v in L[kind][idx].vertices)
            sd = rs.choice((-1, 1))
            for j in range(rs.randint(2, 5)):
                yy = rs.uniform(-0.2, 0.2) if kind == "slab" else rs.choice((-0.08, 0.08)); zz = rs.uniform(-0.03, 0.03) if kind == "slab" else rs.choice((-0.08, 0.08))
                ln = rs.uniform(0.15, 0.55)
                P = [M @ Vector((sd * hx * 0.6, yy, zz)), M @ Vector((sd * (hx + ln * 0.4), yy + rs.uniform(-0.04, 0.04), zz + rs.uniform(-0.04, 0.05))),
                     M @ Vector((sd * (hx + ln * 0.8), yy + rs.uniform(-0.14, 0.14), zz + rs.uniform(-0.2, 0.16)))]
                for t in P:
                    t.z = max(t.z, z + 0.012)
                tube("rk_rebar", P, 0.0075, mat_rebar(), raw=True, res=1)
    bpy.context.view_layer.update()
    # ---- toz dolgusu parçaların hemen altında; kırıntı üst yüzeye serpilir
    mound("rk_mound", Z > -0.035, Z, mat_dust())
    H = siperkit.Heap(x - ex, x + ex, y - ey, y + ey, 0.03, -9.0)
    H.raster(objs)
    top = np.maximum(siperkit._blur(np.maximum(H.H - z, -0.05), 1), -0.05)
    n = int(520 * math.pi * r * r * squash[0] * squash[1] * crumb)
    t = rs.random_sample(n) ** 0.55 * 1.42; a = rs.uniform(0, 6.283, n)
    px, py = r * t * np.cos(a) * squash[0], r * t * np.sin(a) * squash[1]
    ok = (np.abs(px) < ex * 0.98) & (np.abs(py) < ey * 0.98); px, py, t = px[ok], py[ok], t[ok]
    zi = Z[np.clip(((px + ex) / res).astype(int), 0, X.shape[0] - 1), np.clip(((py + ey) / res).astype(int), 0, X.shape[1] - 1)]
    zt = top[np.clip(((px + ex) / 0.03).astype(int), 0, top.shape[0] - 1), np.clip(((py + ey) / 0.03).astype(int), 0, top.shape[1] - 1)]
    on = rs.random_sample(len(px)) < 0.16
    zz = np.where(on, np.maximum(zi, zt), np.maximum(zi, 0.0))
    sz = 0.008 + 0.034 * rs.random_sample(len(px)) ** 2.6; sz = np.where(on, sz * 0.7, sz)
    crumbs("rk_crumbs", x + px, y + py, z + zz, sz, crumb_tones(rs, len(px), 0.3), rs)
    for k in range(rebar // 2):                                   # yığından fırlamış tek demirler
        t, a = rs.uniform(0, 0.6), rs.uniform(0, 6.283); px, py = r * t * math.cos(a) * squash[0], r * t * math.sin(a) * squash[1]
        d = np.array([rs.uniform(-1, 1), rs.uniform(-1, 1), rs.uniform(0.35, 1.0)]); ln = rs.uniform(0.35, 0.9); p0 = np.array([x + px, y + py, z + at(px, py)])
        tube("rk_rebar", [tuple(p0), tuple(p0 + d * ln * 0.5), tuple(p0 + d * ln + np.array([rs.uniform(-0.25, 0.25), rs.uniform(-0.25, 0.25), -rs.uniform(0, 0.3)]))], 0.0078, mat_rebar(), res=1)
    return objs


def heap_fn(K):
    """street.py'deki pile(...) çağrılarıyla aynı imza."""
    def pile(x, y, r, h, seed, n=60, z=0.0, squash=(1.0, 1.0), planks=4, rebar=3, **kw):
        return heap(x, y, r, h, seed, z, squash, planks, rebar, **kw)
    return pile


# ------------------------------------------------------------------ yıkık tuğla duvar (tek tek tuğla)
def garden_wall(x0, x1, y, top, seed, plaster=(0.80, 0.86, 0.76), cover=0.5, z0=-0.06, thick=0.23):
    """İki sıra örülmüş, üstü yıkılmış duvar: her tuğla ayrı, derzi içeride; sıvanın kenarı kalınlığıyla kırık.
    top(x): kalan yükseklik (m)."""
    import stonekit as SK
    rs = np.random.RandomState(seed)
    cl, ch = 0.235, 0.072
    T = lambda u: top(np.asarray(u, float)) + (fbm(np.asarray(u, float), np.asarray(u, float) * 0, 1.7, 4, seed + 3) - 0.5) * 0.55
    ys = (y - 0.055, y - thick + 0.055)
    nr = int((float(np.max(T(np.linspace(x0, x1, 200)))) + 0.3) / ch) + 1
    crest = []
    for leaf, yy in enumerate(ys):
        for r in range(nr):
            z = z0 + (r + 0.5) * ch
            n = int((x1 - x0) / cl) + 2
            for i in range(n):
                xx = x0 + (i + 0.5 * ((r + leaf) % 2)) * cl
                if xx > x1:
                    continue
                e0 = (xx - x0) - 0.35 * fbm(z, 0.0, 6.0, 3, seed + 21 + leaf); e1 = (x1 - xx) - 0.35 * fbm(z, 0.0, 6.0, 3, seed + 31 + leaf)
                d = float(T(xx)) + leaf * 0.05 + rs.normal() * 0.03 - z
                if d < 0 or min(e0, e1) < 0:
                    continue
                edge = d < ch * 1.25 or min(e0, e1) < cl * 0.7
                if edge and rs.random_sample() < 0.22:
                    continue
                kind = "half" if edge and rs.random_sample() < 0.6 else "brick"
                j = 1.0 if not edge else 3.5
                o = piece(kind, rs, (xx + rs.normal() * 0.003 * j, yy + rs.normal() * 0.0035 * j, z + (rs.uniform(-0.004, 0.012) if edge else 0)), 1.0,
                          (rs.normal() * 0.012 * j, rs.normal() * 0.010 * j, rs.normal() * 0.012 * j + (math.pi if rs.random_sample() < 0.5 else 0)))
                if edge:
                    crest.append((xx, yy, z + ch * 0.5))
    # derz ve iç dolgu: tuğla yüzünden 9 mm içeride
    fld = lambda U, V: np.minimum(np.minimum(T(U) - 0.03 - V + (fbm(U, V, 9.0, 3, seed + 6) - 0.5) * 0.10, (U - x0) - 0.35 * fbm(V, V * 0, 6.0, 3, seed + 21)), (x1 - U) - 0.35 * fbm(V, V * 0, 6.0, 3, seed + 31))
    vm = float(np.max(T(np.linspace(x0, x1, 200))))
    SK.contour_plate("wall_mortar", fld, x0, x1, z0, vm + 0.1, 0.03, thick - 0.018, lambda u, v, w: (u, y - 0.0095 - w, v), mat_mortar(), None, seed, 0.02)
    # sıva: kalkmış, haritadaki lekeler gibi
    q = lambda U, V: fbm(U, V * 1.35, 0.95, 5, seed + 9, 0.6) - 0.5 - (0.5 - cover) * 0.6 - 0.20 * np.clip(1 - (V - z0) / 0.42, 0, 1) ** 1.5 - (fbm(U, V, 8.0, 4, seed + 11) - 0.5) * 0.09
    pf = lambda U, V: np.minimum(np.minimum(q(U, V) * 0.8, T(U) - 0.10 - V + (fbm(U, V, 4.0, 4, seed + 14) - 0.5) * 0.24), np.minimum(U - x0 - 0.12, x1 - 0.12 - U))
    o = SK.contour_plate("wall_plaster", pf, x0, x1, z0, vm, 0.018, 0.019, lambda u, v, w: (u, y + 0.021 + (fbm(u, v, 1.3, 3, seed + 4) - 0.5) * 0.012 - w, v), mat_plaster(), None, seed + 1, 0.012)
    if o is not None:
        o.color = (*plaster, 1.0)
    # tepede oynak tuğla ve harç, dipte dökülenler
    for (cx, cy, cz) in crest:
        if rs.random_sample() < 0.10:
            piece("half" if rs.random_sample() < 0.7 else "brick", rs, (cx + rs.uniform(-0.1, 0.1), cy + rs.uniform(-0.05, 0.05), cz + 0.03), 1.0, (rs.normal() * 0.16, rs.normal() * 0.16, rs.uniform(0, 6.28)))
    nc = len(crest) * 5
    c = np.array(crest)[rs.randint(0, len(crest), nc)]
    crumbs("wall_crest", c[:, 0] + rs.uniform(-0.12, 0.12, nc), c[:, 1] + rs.uniform(-0.05, 0.05, nc), c[:, 2] - 0.012, 0.006 + 0.022 * rs.random_sample(nc) ** 2.2, crumb_tones(rs, nc, 0.45), rs)
    nf = int((x1 - x0) * 260)
    fx = rs.uniform(x0 - 0.3, x1 + 0.3, nf); fy = y + np.where(rs.random_sample(nf) < 0.72, 1, -1) * np.abs(rs.normal(0, 0.30, nf)) + 0.02
    crumbs("wall_foot", fx, fy, np.full(nf, 0.0), 0.007 + 0.032 * rs.random_sample(nf) ** 2.8, crumb_tones(rs, nf, 0.5), rs)
    for k in range(int((x1 - x0) * 5.5)):
        kind = _pick(rs, [("half", 0.5), ("brick", 0.25), ("lump", 0.12), ("flake", 0.13)])
        yy = y + (0.10 + abs(rs.normal(0, 0.42))) * (1 if rs.random_sample() < 0.75 else -1) - (0.12 if False else 0)
        flat = kind in ("brick", "half")
        piece(kind, rs, (rs.uniform(x0, x1), yy if yy > y else yy - thick, 0.028 if flat else 0.02), rs.uniform(0.75, 1.0), (rs.normal() * 0.13, rs.normal() * 0.13, rs.uniform(0, 6.28)) if flat or kind == "flake" else None)


def mat_mortar():
    if "rk_mortar" in bpy.data.materials:
        return bpy.data.materials["rk_mortar"]
    b = MB("rk_mortar"); v = common._obj_vec(b)
    T = _tex_layer(b, v, "concrete_debris", 0.6, (1, 1, 1), 0.2)
    return _finish(b, _mul(b, _desat(b, T["col"], 0.3, 0.72), (0.95, 0.88, 0.76)), 0.96, b.math("ADD", T["h"], b.noise(v, 50.0, 4)), 0.7, 0.008, 0.3)


# ------------------------------------------------------------------ iri döşeme plakası
def mat_slab():
    """Döşeme: üst yüzü şap ve karo izi, kırık kenarı çakıllı."""
    if "rk_slab" in bpy.data.materials:
        return bpy.data.materials["rk_slab"]
    b = MB("rk_slab"); v = _vec(b)
    A = _tex_layer(b, v, "concrete_floor_damaged_01", 2.2, (1, 1, 1), 0.2)
    A2 = _tex_layer(b, v, "damaged_concrete_floor_02", 1.8, (1, 1, 1), 1.0)
    B = _tex_layer(b, v, "concrete_debris", 0.6, (1, 1, 1), 0.7)
    mr = b.node("ShaderNodeMapRange", i_From_Min=0.45, i_From_Max=0.56); b.link(b.noise(v, 0.9, 5, 0.62), mr.inputs[0])
    top = b.mix(mr.outputs[0], _desat(b, A["col"], 0.4, 1.75), _desat(b, A2["col"], 0.35, 0.95))
    top = _mul(b, top, b.ramp(b.noise(v, 4.0, 7, 0.7), [(0.3, (0.55, 0.52, 0.48)), (0.68, (1.08, 1.04, 0.98))]))
    nz = b.node("ShaderNodeSeparateXYZ"); b.link(b.node("ShaderNodeTexCoord").outputs["Normal"], nz.inputs[0])
    k = b.node("ShaderNodeMapRange", i_From_Min=0.86, i_From_Max=0.62); b.link(b.math("ABSOLUTE", nz.outputs[2]), k.inputs[0])
    vo = b.node("ShaderNodeTexVoronoi", i_Scale=34.0); b.link(v, vo.inputs["Vector"])
    sep = b.node("ShaderNodeSeparateColor"); b.link(vo.outputs["Color"], sep.inputs[0])
    edge = _mul(b, _desat(b, B["col"], 0.4, 1.0), b.ramp(sep.outputs[0], [(0.0, (0.5, 0.47, 0.43)), (0.6, (0.95, 0.92, 0.87)), (0.95, (1.25, 1.18, 1.08))]))
    h = b.math("ADD", b.math("MULTIPLY", b.mix(mr.outputs[0], A["h"], A2["h"]), 0.8), b.math("MULTIPLY", k.outputs[0], b.math("MULTIPLY", vo.outputs["Distance"], -1.0)))
    return _finish(b, b.mix(k.outputs[0], top, edge), 0.93, h, 0.7, 0.012, 0.45)


# ------------------------------------------------------------------ tanksavar kirpi
def hedgehog(x, y, z, s=1.0, seed=0, rz=None):
    """Çek kirpisi: birbirine dik üç çelik profil, ortada guse levhası ve perçinler; üç ayağı yerde."""
    from stonekit import _mesh
    import ruinkit as RK
    rs = random.Random(seed)
    L, W, t = 1.55 * s, 0.13 * s, 0.013
    m = mat_iron()
    # üç dik eksen, (1,1,1) dik gelecek biçimde yatırılır: üç uç yere değer
    q = Vector((1, 1, 1)).normalized().rotation_difference(Vector((0, 0, 1)))
    root = bpy.data.objects.new("hedgehog", None); link(root, props_coll)
    ax = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]
    off = [Vector((0, 0.5, 0.5)), Vector((0.5, 0, -0.5)), Vector((-0.5, -0.5, 0))]
    low = 0.0
    parts_ = []
    for a, o_ in zip(range(3), off):
        d, u, v = ax[a], ax[(a + 1) % 3], ax[(a + 2) % 3]
        c = o_ * W * 0.98
        for (cu, cv, su, sv) in ((0, -W / 2, W, t), (0, W / 2, W, t), (0, 0, t, W)):          # I profil: iki başlık, bir gövde
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
            for w in bm.verts:
                p = d * w.co.x * L + u * (w.co.y * su + cu) + v * (w.co.z * sv + cv) + c
                w.co = q @ p
            bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if (e.verts[0].co - e.verts[1].co).length > L * 0.5], cuts=12, use_grid_fill=True)
            me = bpy.data.meshes.new("hh"); bm.to_mesh(me); bm.free(); me.materials.append(m)
            o = new_obj("hh", me, props_coll); bv = o.modifiers.new("b", "BEVEL"); bv.width = 0.003; bv.segments = 1; bv.limit_method = "ANGLE"
            o.parent = root; parts_.append(o); low = min(low, min(w.co.z for w in me.vertices))
    for a in range(3):                                                                        # guse levhaları ve cıvatalar
        n, u, v = ax[a], ax[(a + 1) % 3], ax[(a + 2) % 3]
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for w in bm.verts:
            w.co = q @ (n * (w.co.x * 0.012 + W * 0.6) + u * w.co.y * W * 2.1 + v * w.co.z * W * 2.1)
        for i in range(4):
            r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.013)
            for w in r["verts"]:
                w.co = q @ (n * (W * 0.6 + 0.008) + u * (0.8 if i % 2 else -0.8) * W + v * (0.8 if i // 2 else -0.8) * W) + w.co
        me = bpy.data.meshes.new("gus"); bm.to_mesh(me); bm.free(); me.materials.append(m)
        o = new_obj("gus", me, props_coll); o.parent = root
    root.location = (x, -y, z - low - 0.02)
    root.rotation_euler = (0, 0, rs.uniform(0, 6) if rz is None else rz)
    return root


def mat_iron():
    """Açıkta paslanmış kalın çelik: koyu kahve pas, köşelerde sürtünmüş metal, üstte toz."""
    if "rk_iron" in bpy.data.materials:
        return bpy.data.materials["rk_iron"]
    b = MB("rk_iron"); v = _vec(b)
    T = _tex_layer(b, v, "rusty_metal_04", 0.9, (1, 1, 1), 0.3)
    n = b.noise(v, 11.0, 7, 0.7)
    col = b.ramp(n, [(0.26, (0.030, 0.021, 0.017)), (0.45, (0.080, 0.046, 0.030)), (0.6, (0.135, 0.075, 0.044)), (0.78, (0.20, 0.118, 0.070))])
    col = b.mix(0.35, col, _desat(b, T["col"], 0.5, 0.7))
    return _finish(b, col, 0.86, b.math("ADD", n, T["h"]), 0.6, 0.005, 0.4)
