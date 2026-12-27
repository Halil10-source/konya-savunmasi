"""Siper parçaları: malzemeler ve tek tek eşyalar (lastik, kalas, levha, varil, bariyer, zırh levhası…).
build_barricade.py bunları yığar, devirir ve çizer. Yerel eksen: x düşmana doğru, y hat boyunca, z yukarı (metre)."""
import bpy, bmesh, math, random, os
import numpy as np
from mathutils import Vector, Matrix
from common import *
from common import _tex_layer, _grime
import parts
from parts import m as GPX
import street
from ruinkit import fbm, broken_slab, tube, raw_mesh

# ------------------------------------------------------------------ malzemeler
def _rand_vec(b, k=(13.7, 7.3, 3.1)):
    """Nesne koordinatı + nesneye özgü rastgele kayma: aynı ağı paylaşan kopyalar aynı dokuyu göstermesin."""
    tc = b.node("ShaderNodeTexCoord")
    oi = b.objinfo()
    cmb = b.node("ShaderNodeCombineXYZ")
    for i, kk in enumerate(k):
        b.link(b.math("MULTIPLY", oi.outputs["Random"], kk), cmb.inputs[i])
    add = b.node("ShaderNodeVectorMath", operation="ADD")
    b.link(tc.outputs["Object"], add.inputs[0]); b.link(cmb.outputs[0], add.inputs[1])
    return add.outputs[0], oi


def pbr(name, asset, size=1.0, tint=(1, 1, 1), objtint=False, rough_mul=1.0, metal=0.0, bump=0.6, grime=0.35):
    b = MB(name)
    vec, oi = _rand_vec(b)
    if not has_tex(asset):
        b.set("Base Color", tuple(c * 0.4 for c in tint)); b.set("Roughness", 0.8)
        return b.mat
    L = _tex_layer(b, vec, asset, size, tint)
    col = L["col"]
    if objtint:
        m = b.mix(1.0, col, oi.outputs["Color"]); m.node.blend_type = "MULTIPLY"; col = m
    col = _grime(b, vec, col, grime)
    b.set("Base Color", col)
    b.set("Roughness", b.math("MINIMUM", b.math("MULTIPLY", L["rough"], rough_mul), 1.0))
    b.set("Metallic", metal)
    b.bump(L["h"], bump, 0.02)
    return b.mat


def mat_paintrust(name, rust_asset="rusty_metal_02", amount=0.5, chip=0.5, gloss=0.5):
    """Boyalı metal: nesne rengi boya, gürültü maskesiyle pas lekeleri, ufak boya kalkıkları, kir.
    amount: pas oranı (nesnenin rastgele değeri de ekler: her kopya farklı paslanır)."""
    b = MB(name)
    vec, oi = _rand_vec(b)
    R = _tex_layer(b, vec, rust_asset, 0.9) if has_tex(rust_asset) else {"col": (0.25, 0.1, 0.04), "rough": 0.85, "h": b.noise(vec, 20)}
    pz = b.node("ShaderNodeSeparateXYZ"); b.link(b.node("ShaderNodeTexCoord").outputs["Object"], pz.inputs[0])
    n = b.noise(vec, 2.2, 8.0, 0.65)
    # pas: gürültü + dipte daha çok (yerden nem) + nesneye özgü kayma
    base = b.math("ADD", n, b.math("MULTIPLY", b.math("SUBTRACT", 0.5, b.math("MINIMUM", pz.outputs[2], 1.0)), 0.25))
    base = b.math("ADD", base, b.math("MULTIPLY", b.math("SUBTRACT", oi.outputs["Random"], 0.5), 0.12))
    mr = b.node("ShaderNodeMapRange", i_From_Min=0.66 - amount * 0.22, i_From_Max=0.72 - amount * 0.22)
    b.link(base, mr.inputs[0])
    rust = mr.outputs[0]
    # boya kalkıkları: küçük, keskin kenarlı çıplak metal adacıkları
    cn = b.noise(vec, 16.0, 4.0, 0.5)
    cm = b.node("ShaderNodeMapRange", i_From_Min=0.69 - chip * 0.08, i_From_Max=0.7 - chip * 0.08)
    b.link(cn, cm.inputs[0])
    paint = b.mix(0.0, oi.outputs["Color"], (1, 1, 1))
    paint = _grime(b, vec, paint, 0.55)
    # akıntı izi: dikey uzamış kir
    st = b.node("ShaderNodeMapping"); st.inputs["Scale"].default_value = (9.0, 9.0, 0.6); b.link(vec, st.inputs["Vector"])
    sn = b.noise(st.outputs[0], 1.0, 3.0, 0.5)
    streak = b.ramp(sn, [(0.45, (1, 1, 1)), (0.7, (0.62, 0.55, 0.46))])
    paint = b.mix(0.8, paint, streak); paint.node.blend_type = "MULTIPLY"
    col = b.mix(cm.outputs[0], paint, (0.3, 0.29, 0.27))
    col = b.mix(rust, col, R["col"])
    b.set("Base Color", col)
    rgh = b.math("ADD", b.math("MULTIPLY", rust, b.math("SUBTRACT", R["rough"] if not isinstance(R["rough"], float) else 0.85, 1.0 - gloss)), 1.0 - gloss)
    b.set("Roughness", b.math("MINIMUM", rgh, 1.0))
    b.set("Metallic", b.math("MULTIPLY", cm.outputs[0], 0.7))
    hb = b.math("ADD", b.math("MULTIPLY", rust, R["h"] if not isinstance(R["h"], float) else 0.5), b.math("MULTIPLY", cm.outputs[0], -0.3))
    b.bump(hb, 0.7, 0.01)
    return b.mat


def mat_tire():
    b = MB("tire")
    vec, oi = _rand_vec(b)
    n = b.noise(vec, 40.0, 6.0, 0.6)
    dust = b.noise(vec, 3.0, 5.0, 0.6)
    col = b.mix(b.math("MULTIPLY", b.math("SUBTRACT", dust, 0.4), 1.5), (0.028, 0.027, 0.026), (0.2, 0.17, 0.13))
    b.set("Base Color", col)
    b.set("Roughness", 0.88)
    # diş deseni: açısal bantlar
    w = b.node("ShaderNodeTexWave", i_Scale=6.0, i_Distortion=0.5); w.wave_type = "RINGS"
    b.link(vec, w.inputs["Vector"])
    b.bump(b.math("ADD", w.outputs["Fac"], b.math("MULTIPLY", n, 0.6)), 0.6, 0.01)
    return b.mat


def mat_bag(name, kind):
    """Torba: çuval bezi (taranmış), beyaz/yeşil dokuma polipropilen (prosedürel örgü)."""
    if kind == "hessian":
        return pbr(name, "hessian_230", 0.5, (1.0, 0.92, 0.78), objtint=True, grime=0.5, bump=0.8)
    b = MB(name)
    vec, oi = _rand_vec(b)
    base = (0.58, 0.56, 0.5) if kind == "poly" else (0.24, 0.31, 0.2)
    w1 = b.node("ShaderNodeTexWave", i_Scale=90.0); w1.wave_type = "BANDS"; w1.bands_direction = "X"
    w2 = b.node("ShaderNodeTexWave", i_Scale=90.0); w2.wave_type = "BANDS"; w2.bands_direction = "Y"
    b.link(vec, w1.inputs["Vector"]); b.link(vec, w2.inputs["Vector"])
    weave = b.math("MULTIPLY", w1.outputs["Fac"], w2.outputs["Fac"])
    dirt = b.noise(vec, 3.5, 6.0, 0.65)
    col = b.mix(b.math("MULTIPLY", b.math("SUBTRACT", dirt, 0.35), 1.6), base, (0.3, 0.25, 0.18))
    col = b.mix(1.0, col, oi.outputs["Color"]); col.node.blend_type = "MULTIPLY"
    b.set("Base Color", col)
    b.set("Roughness", 0.75)
    b.bump(b.math("ADD", weave, b.math("MULTIPLY", dirt, 0.8)), 0.5, 0.01)
    return b.mat


def mat_fence():
    """Tel örgü: çapraz tel ızgarası alfa maskesi (arkası görünür)."""
    b = MB("fence")
    tc = b.node("ShaderNodeTexCoord").outputs["Object"]
    sp = b.node("ShaderNodeSeparateXYZ"); b.link(tc, sp.inputs[0])
    k = 1.0 / 0.06

    def band(a, bb):
        u = b.math("MULTIPLY", b.math(a, sp.outputs[1], sp.outputs[2]), k)
        return b.math("ABSOLUTE", b.math("SUBTRACT", b.math("FRACT", u), 0.5))
    m = b.math("MAXIMUM", band("ADD", 0), band("SUBTRACT", 0))
    alpha = b.math("GREATER_THAN", m, 0.4)
    b.set("Alpha", alpha)
    rn = b.noise(tc, 4.0)
    b.set("Base Color", b.mix(b.math("GREATER_THAN", rn, 0.55), (0.45, 0.45, 0.43), (0.3, 0.13, 0.05)))
    b.set("Metallic", 0.7); b.set("Roughness", 0.5)
    return b.mat


def mat_glass():
    b = MB("glass")
    b.set("Base Color", (0.5, 0.6, 0.55)); b.set("Roughness", 0.15); b.set("Transmission Weight", 0.8)
    b.set("Alpha", 0.55)
    return b.mat


def mat_plain(name, col, rough=0.6, metal=0.0, objtint=False, nz=0.35):
    b = MB(name)
    vec, oi = _rand_vec(b)
    n = b.noise(vec, 6.0, 6.0, 0.6)
    c = b.mix(b.math("MULTIPLY", b.math("SUBTRACT", n, 0.4), nz * 2), col, tuple(x * 0.45 for x in col))
    if objtint:
        c = b.mix(1.0, c, oi.outputs["Color"]); c.node.blend_type = "MULTIPLY"
    b.set("Base Color", c); b.set("Roughness", rough); b.set("Metallic", metal)
    b.bump(n, 0.25, 0.01)
    return b.mat


MAT = {
    "hessian": mat_bag("hessian", "hessian"),
    "poly": mat_bag("polybag", "poly"),
    "green": mat_bag("greenbag", "green"),
    "sand": pbr("sand", "dirt", 0.8, (1.05, 0.95, 0.8), grime=0.2),
    "wood": pbr("wood", "old_planks_02", 1.6, (1, 1, 1), objtint=True, bump=0.8),
    "wood2": pbr("wood2", "weathered_planks", 1.6, (1, 1, 1), objtint=True, bump=0.8),
    "wood3": pbr("wood3", "rough_wood", 1.0, (1, 1, 1), objtint=True, bump=0.8),
    "wood4": pbr("wood4", "brown_planks_03", 1.6, (1, 1, 1), objtint=True, bump=0.8),
    "tire": mat_tire(),
    "corr": pbr("corr", "rusty_corrugated_iron", 1.4, metal=0.25, bump=0.5),
    "corr2": pbr("corr2", "worn_corrugated_iron", 1.4, metal=0.35, bump=0.5),
    "rust": pbr("rust", "rusty_metal_03", 0.8, (0.62, 0.52, 0.48), metal=0.3, bump=0.8),
    "rust2": pbr("rust2", "rusty_metal_02", 0.8, (0.62, 0.54, 0.5), metal=0.3, bump=0.8),
    "steel": pbr("steelsheet", "rusty_metal_sheet", 1.2, metal=0.4, bump=0.6),
    "shutter": pbr("shutter", "painted_metal_shutter", 1.2, metal=0.2, bump=0.6),
    "concrete": pbr("concrete", "hacked_concrete", 2.4, (0.78, 0.76, 0.72), bump=0.9),
    "concrete2": pbr("concrete2", "brushed_concrete", 1.2, (0.95, 0.94, 0.9), bump=0.6),
    "block": pbr("block", "concrete_debris", 0.6, (0.9, 0.88, 0.84), bump=1.0),
    "brick": pbr("brick", "castle_brick_broken_06", 1.2, (1.0, 0.8, 0.7), bump=0.8),
    "paint": mat_paintrust("paintrust", amount=0.45),
    "paint_new": mat_paintrust("paintless", amount=0.2, chip=0.3, gloss=0.6),
    "paint_old": mat_paintrust("paintold", "rusty_metal_03", amount=0.75, chip=0.8, gloss=0.3),
    "iron": mat_plain("iron", (0.07, 0.065, 0.06), 0.45, 0.8),
    "wire": mat_plain("wire", (0.36, 0.35, 0.33), 0.35, 0.9),
    "plastic": mat_plain("plastic", (1, 1, 1), 0.45, objtint=True, nz=0.25),
    "tarp": mat_plain("tarp", (1, 1, 1), 0.7, objtint=True, nz=0.5),
    "fence": mat_fence(),
    "glass": mat_glass(),
    "paper": mat_plain("paper", (0.5, 0.48, 0.42), 0.9, nz=0.5),
    "brass": mat_plain("brass", (0.75, 0.55, 0.22), 0.3, 1.0, nz=0.2),
    "bottle": mat_plain("bottle", (0.12, 0.3, 0.1), 0.1, nz=0.1),
    "rag": mat_plain("rag", (1, 1, 1), 0.95, objtint=True, nz=0.6),
    "berm": mat_layered("berm", ("dirt", 1.4, (0.72, 0.64, 0.54)), [
        {"asset": "rubble", "size": 1.2, "scale": 1.4, "lo": 0.5, "hi": 0.62, "bump": 1.2, "tint": (0.72, 0.68, 0.62)},
        {"asset": "gravel_stones", "size": 0.9, "scale": 2.2, "lo": 0.6, "hi": 0.7, "tint": (0.7, 0.66, 0.6)},
        {"asset": "concrete_debris", "size": 0.8, "scale": 1.7, "lo": 0.64, "hi": 0.72, "bump": 1.2, "tint": (0.62, 0.6, 0.56)},
    ], grime=0.35, normal=1.0),
}
street.materials(MAT_ST := dict(MAT), GPX, {"burn": [(0, 0, 0.01, 0.0)], "rubble": [(0, 0, 0.01, 0.0)]})
MAT_ST["steelplate"] = mat_layered("bar_steelplate", ("rusty_painted_metal", 1.6, (0.26, 0.29, 0.27)), [
    {"asset": "rusty_metal_03", "size": 1.0, "tint": (0.42, 0.3, 0.24), "scale": 0.9, "lo": 0.5, "hi": 0.6}], grime=0.5, metal=0.35)
MAT["darkiron"] = pbr("darkiron", "rusty_metal_03", 0.8, (0.2, 0.155, 0.135), metal=0.45, bump=0.8, grime=0.5)
for k_ in ("bag1", "bag2", "bag3", "timber", "tarp", "tarpb", "tin", "steelplate", "green2", "rust2", "steel2", "conc", "carcass", "black", "cloth"):
    MAT["s_" + k_] = MAT_ST[k_]
BAGS = [MAT["s_bag1"], MAT["s_bag1"], MAT["s_bag2"], MAT["s_bag3"]]
WOODS = ("wood", "wood2", "wood3", "wood4")


def add_fade(mat):
    """Zemin setinin kenarı: 'fade' öznitelik + gürültü -> düzensiz, yumuşak alfa (harita zeminine karışır)."""
    nt = mat.node_tree
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "fade"
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"
    nt.links.new(nz.outputs["Fac"], ad.inputs[0]); ad.inputs[1].default_value = 0.7
    nt.links.new(at.outputs["Fac"], ad.inputs[2])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.55; mr.inputs["From Max"].default_value = 0.85
    nt.links.new(ad.outputs[0], mr.inputs[0])
    nt.links.new(mr.outputs[0], nt.nodes["Principled BSDF"].inputs["Alpha"])


add_fade(MAT["berm"])
PAINT_COLS = [(0.16, 0.25, 0.42), (0.55, 0.12, 0.08), (0.2, 0.3, 0.18), (0.52, 0.5, 0.44), (0.62, 0.45, 0.12),
              (0.12, 0.12, 0.13), (0.3, 0.45, 0.5), (0.5, 0.48, 0.4), (0.38, 0.18, 0.1)]


def wood_tint(rs):
    g = rs.uniform(0.55, 1.15)
    return (g * rs.uniform(0.95, 1.1), g * rs.uniform(0.9, 1.0), g * rs.uniform(0.8, 0.95), 1)


# ------------------------------------------------------------------ geometri yardımcıları
def mesh_obj(name, bm, mat, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.materials.append(mat)
    return bpy.data.objects.new(name, me)


def _xf(o, loc, rot, color):
    o.location = loc
    o.rotation_euler = rot
    if color is not None:
        o.color = color if len(color) == 4 else (*color, 1)
    return o


def cube(name, sx, sy, sz, mat, bevel=0.0, seg=2, loc=(0, 0, 0), rot=(0, 0, 0), color=None, jag=0.0, rs=None):
    """Tabanı yerel z=0'da kutu. jag>0: üst uç kırık (köşeler rastgele aşağı)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z = v.co.z * sz + sz / 2
    if jag and rs:
        for v in bm.verts:
            if v.co.z > sz - 1e-4:
                v.co.z -= rs.uniform(0, jag)
    o = mesh_obj(name, bm, mat)
    if bevel:
        md = o.modifiers.new("bv", "BEVEL"); md.width = bevel; md.segments = seg
    return _xf(o, loc, rot, color)


def cyl(name, r, h, mat, seg=20, loc=(0, 0, 0), rot=(0, 0, 0), color=None, r2=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h / 2))
    o = mesh_obj(name, bm, mat, smooth)
    if smooth:
        o.data.set_sharp_from_angle(angle=math.radians(40)) if hasattr(o.data, "set_sharp_from_angle") else None
    return _xf(o, loc, rot, color)


def torus(name, R, r, mat, flat=0.75):
    bm = bmesh.new()
    seg, rsg = 28, 12
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ring = []
        for j in range(rsg):
            b_ = 2 * math.pi * j / rsg
            x = (R + r * math.cos(b_)) * math.cos(a)
            y = (R + r * math.cos(b_)) * math.sin(a)
            z = r * flat * math.sin(b_)
            ring.append(bm.verts.new((x, y, z)))
        verts.append(ring)
    for i in range(seg):
        for j in range(rsg):
            bm.faces.new((verts[i][j], verts[(i + 1) % seg][j], verts[(i + 1) % seg][(j + 1) % rsg], verts[i][(j + 1) % rsg]))
    return mesh_obj(name, bm, mat, True)


def grid_obj(name, nu, nv, fn, mat, smooth=True):
    """(u,v) ∈ [0,1]² -> (x,y,z) yüzeyi."""
    bm = bmesh.new()
    vs = [[bm.verts.new(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    return mesh_obj(name, bm, mat, smooth)


def corr_sheet(w, h, mat, rs, pitch=0.076, amp=0.016, bend=0.0, dents=3, torn=0.0, color=None):
    """Oluklu sac: gerçek oluk geometrisi, eğilme, göçükler, yırtık üst kenar. Yerel: genişlik y, boy z, oluk x."""
    dl = [(rs.uniform(-w / 2, w / 2), rs.uniform(0, h), rs.uniform(0.1, 0.3), rs.uniform(-0.06, 0.06)) for _ in range(dents)]
    tear = [rs.uniform(0, torn) for _ in range(6)]

    def f(u, v):
        y = -w / 2 + w * u
        tv = tear[min(5, int(u * 6))] * (1 - abs(u * 6 % 1 - 0.5))
        z = h * v * (1 - tv / max(h, 0.01))
        x = amp * math.sin(2 * math.pi * y / pitch) + bend * (z / h) ** 2
        for (dy, dz, r, d) in dl:
            q = ((y - dy) ** 2 + (z - dz) ** 2) / (r * r)
            x += d * math.exp(-q)
        return (x, y, z)
    o = grid_obj("corr", int(w / pitch * 6), 6, f, mat)
    if color is not None:
        o.color = (*color, 1)
    return o


def curve_obj(name, pts, r, mat):
    cd = bpy.data.curves.new(name, "CURVE"); cd.dimensions = "3D"; cd.bevel_depth = r; cd.bevel_resolution = 2
    spl = cd.splines.new("POLY"); spl.points.add(len(pts) - 1)
    for k, p in enumerate(pts):
        spl.points[k].co = (p[0], p[1], p[2], 1)
    o = bpy.data.objects.new(name, cd); o.data.materials.append(mat)
    return o


# ------------------------------------------------------------------ parça sistemi
class Piece:
    """kök boş nesne + çocuklar. pose=(x, y, z, rx, ry, rz) metre/radyan (yerel sahne, x düşmana doğru).
    lie: devrilince yerde kalınlığın yarısı; height: ayakta yükseklik; kind: kırılınca bırakılan enkaz."""
    def __init__(self, objs, height, lie, kind, fall="tip"):
        self.objs, self.height, self.lie, self.kind, self.fall = objs, height, lie, kind, fall


def place(coll, piece, pose):
    root = bpy.data.objects.new("piece", None)
    coll.objects.link(root)
    x, y, z, rx, ry, rz = pose
    root.location = (x, -y, z)
    root.rotation_euler = (rx, ry, rz)
    for o in piece.objs:
        oc = o.copy()
        coll.objects.link(oc)
        oc.parent = root
    return root


# ------------------------------------------------------------------ parçalar
def tire_p(rs, standing=False):
    big = rs.random() < 0.3
    t = torus("tire", 0.33 if big else 0.29, 0.12 if big else 0.105, MAT["tire"])
    t.location.z = 0.09
    if standing:
        t.rotation_euler = (1.5708, 0, 0); t.location.z = 0.42
        return Piece([t], 0.8, 0.09, "rubber", fall="flat")
    return Piece([t], 0.18, 0.09, "rubber", fall="slide")


def plank_p(rs, L, w=None, th=0.03, mat=None, broken=True):
    w = w or rs.uniform(0.1, 0.24)
    o = cube("plank", th, w, L, MAT[mat or rs.choice(WOODS)], bevel=0.004, color=wood_tint(rs), jag=0.14 if broken else 0, rs=rs)
    objs = [o]
    for _ in range(rs.randint(0, 2)):   # çivi başları
        objs.append(cube("nail", 0.012, 0.012, 0.012, MAT["iron"], loc=(th / 2, rs.uniform(-w / 3, w / 3), rs.uniform(0.1, L * 0.8))))
    return Piece(objs, L, th / 2, "wood")


def hplank_p(rs, L, w=None, th=0.03, mat=None):
    w = w or rs.uniform(0.12, 0.24)
    o = cube("hplank", th, L, w, MAT[mat or rs.choice(WOODS)], bevel=0.004, color=wood_tint(rs), loc=(0, 0, -w / 2))
    # kırık uç: bir ucu açılı kes
    if rs.random() < 0.5:
        bm = bmesh.new(); bm.from_mesh(o.data)
        cut = rs.uniform(0.05, 0.25)
        for v in bm.verts:
            if v.co.y > L / 2 - 1e-4 and v.co.z > w / 2 - 1e-4:
                v.co.y -= cut
        bm.to_mesh(o.data); bm.free()
    return Piece([o], w, th / 2, "wood")


def stake_p(rs, L):
    """Sivri uçlu kazık (düşmana eğik)."""
    r = rs.uniform(0.035, 0.06)
    o = cyl("stake", r, L, MAT["wood3"], seg=8, color=wood_tint(rs))
    tip = cyl("tip", r, 0.22, MAT["wood3"], seg=8, loc=(0, 0, L), r2=0.004, color=wood_tint(rs))
    return Piece([o, tip], L, r, "wood")


def post_p(rs, h, r=None):
    r = r or rs.uniform(0.05, 0.075)
    o = cube("post", r * 2, r * 2, h, MAT["wood3"], bevel=0.012, color=wood_tint(rs), jag=0.08, rs=rs)
    return Piece([o], h, r, "wood")


def sheet_p(rs, w, h, mat=None, color=None):
    m = mat or rs.choice(("corr", "corr", "corr2"))
    o = corr_sheet(w, h, MAT[m], rs, bend=rs.uniform(-0.12, 0.12), dents=rs.randint(1, 4), torn=rs.uniform(0, 0.25), color=color)
    return Piece([o], h, 0.02, "metal")


def pallet_p(rs):
    objs = []
    tint = wood_tint(rs)
    for k in range(5):
        if rs.random() < 0.12:
            continue    # kopmuş tahta
        objs.append(cube("slat", 0.022, 0.1, 1.2, MAT["wood2"], loc=(0, -0.5 + k * 0.25, 0), color=tint, jag=0.1 if rs.random() < 0.3 else 0, rs=rs))
    for zz in (0.06, 0.55, 1.04):
        objs.append(cube("stringer", 0.1, 1.15, 0.09, MAT["wood2"], loc=(-0.06, 0, zz), color=tint))
    return Piece(objs, 1.2, 0.08, "wood")


def door_p(rs):
    c = rs.choice(PAINT_COLS)
    o = cube("door", 0.04, 0.82, 1.95, MAT["paint_old"], bevel=0.005, color=c)
    objs = [o]
    for (zz, hh) in ((0.15, 0.7), (1.0, 0.8)):   # panel çıtaları
        objs.append(cube("panel", 0.012, 0.6, hh, MAT["paint_old"], loc=(0.024, 0, zz), color=c))
    objs.append(cube("knob", 0.05, 0.04, 0.04, MAT["iron"], loc=(0.03, 0.3, 0.95)))
    return Piece(objs, 1.95, 0.03, "wood")


def cardoor_p(rs):
    """Araba kapısı: kavisli sac panel, cam çerçevesi, kırık cam, kol, menteşe tarafı yırtık."""
    c = rs.choice(PAINT_COLS)
    objs = []
    W, Hl = 1.05, 0.62

    def f(u, v):
        y = -W / 2 + W * u
        z = Hl * v
        return (0.05 * math.sin(math.pi * v) + 0.03 * math.sin(math.pi * u), y, z)
    objs.append(_xf(grid_obj("cdoor", 12, 6, f, MAT["paint"]), (0, 0, 0), (0, 0, 0), c))
    inner = cube("cdinner", 0.06, W * 0.96, Hl * 0.95, MAT["iron"], loc=(-0.04, 0, 0.01))
    objs.append(inner)
    # pencere çerçevesi
    fr = [((0, -W / 2 + 0.05, Hl), (0, W / 2 - 0.1, Hl)), ]
    objs.append(cube("frameA", 0.03, 0.03, 0.42, MAT["paint"], loc=(0, W / 2 - 0.12, Hl), rot=(-0.35, 0, 0), color=c))
    objs.append(cube("frameT", 0.03, W * 0.72, 0.03, MAT["paint"], loc=(0, -0.05, Hl + 0.39), color=c))
    objs.append(cube("frameB", 0.03, 0.03, 0.4, MAT["paint"], loc=(0, -W / 2 + 0.06, Hl), color=c))
    if rs.random() < 0.6:
        objs.append(cube("glass", 0.006, W * 0.5, rs.uniform(0.1, 0.3), MAT["glass"], loc=(0.0, -0.1, Hl), jag=0.12, rs=rs))
    objs.append(cube("handle", 0.03, 0.12, 0.03, MAT["iron"], loc=(0.06, -0.3, Hl - 0.12)))
    return Piece(objs, Hl + 0.4, 0.05, "metal")


def drum_p(rs):
    c = rs.choice(PAINT_COLS)
    mat = MAT[rs.choice(("paint", "paint_old", "paint"))]
    r, h = 0.29, 0.88
    objs = [cyl("drum", r, h, mat, seg=24, color=c)]
    for zz in (0.29, 0.59):
        objs.append(cyl("rib", r + 0.01, 0.025, mat, seg=24, loc=(0, 0, zz), color=c))
    objs.append(cyl("rim", r + 0.006, 0.02, mat, seg=24, loc=(0, 0, h - 0.01), color=c))
    objs.append(cyl("bung", 0.03, 0.02, MAT["iron"], seg=8, loc=(0.15, 0.08, h)))
    return Piece(objs, h, r, "metal", fall="slide")


def fridge_p(rs):
    c = rs.choice([(0.24, 0.225, 0.19), (0.16, 0.2, 0.19), (0.27, 0.24, 0.19)])
    W, D, Hh = 0.58, 0.58, 1.3
    objs = [cube("fridge", D, W, Hh, MAT["paint_old"], bevel=0.03, color=c)]
    objs.append(cube("gap", 0.01, W * 0.98, 0.01, MAT["iron"], loc=(D / 2, 0, Hh * 0.62)))
    objs.append(cube("handle", 0.04, 0.03, 0.35, MAT["iron"], loc=(D / 2 + 0.02, W / 2 - 0.08, Hh * 0.68)))
    objs.append(cube("grill", 0.02, W * 0.9, 0.08, MAT["iron"], loc=(D / 2, 0, 0.02)))
    return Piece(objs, Hh, D / 2, "metal")


def bedframe_p(rs):
    """Metal karyola: boru çerçeve + yay ızgarası (ayakta, dikine)."""
    c = rs.choice(PAINT_COLS)
    L, W = 1.9, 0.9
    m = MAT["paint_old"]
    objs = [cube("side", 0.035, 0.035, L, m, loc=(0, -W / 2, 0), color=c), cube("side", 0.035, 0.035, L, m, loc=(0, W / 2, 0), color=c)]
    for zz in (0.0, L - 0.035):
        objs.append(cube("end", 0.035, W, 0.035, m, loc=(0, 0, zz), color=c))
    for k in range(1, 9):
        objs.append(cube("spring", 0.008, W, 0.008, MAT["wire"], loc=(0, 0, k * L / 9 + rs.uniform(-0.02, 0.02))))
    for k in range(1, 4):
        objs.append(cube("springv", 0.008, 0.008, L, MAT["wire"], loc=(0, -W / 2 + k * W / 4, 0)))
    return Piece(objs, L, 0.03, "metal")


def sign_p(rs):
    """Trafik levhası: direk + levha (DUR sekizgen, üçgen ya da yuvarlak)."""
    h = rs.uniform(1.7, 2.3)
    pole = cyl("pole", 0.03, h, MAT["paint_old"], seg=10, color=(0.55, 0.55, 0.52))
    kind = rs.choice(("stop", "tri", "round"))
    seg = {"stop": 8, "tri": 3, "round": 24}[kind]
    rr = 0.32
    col = {"stop": (0.6, 0.06, 0.05), "tri": (0.7, 0.68, 0.62), "round": (0.15, 0.25, 0.55)}[kind]
    plate = cyl("plate", rr, 0.012, MAT["paint"], seg=seg, loc=(0.03, 0, h - 0.3), rot=(0, 1.5708, 0), color=col, smooth=False)
    plate.rotation_euler = (0, 1.5708, math.pi / 8 if kind == "stop" else 0)
    plate.rotation_euler = (0 if kind != "tri" else 0, 1.5708, 0)
    rim = cyl("rim", rr * 0.82, 0.014, MAT["paint"], seg=seg, loc=(0.035, 0, h - 0.3), rot=(0, 1.5708, 0),
              color=(0.8, 0.78, 0.7) if kind != "tri" else (0.6, 0.06, 0.05), smooth=False)
    if kind == "tri":
        rim = cyl("rim", rr * 0.7, 0.014, MAT["paint"], seg=3, loc=(0.035, 0, h - 0.3), rot=(0, 1.5708, 0), color=(0.78, 0.76, 0.68), smooth=False)
        plate.color = (0.6, 0.06, 0.05, 1)
    return Piece([pole, plate, rim], h, 0.03, "metal")


def crate_p(rs, plastic=None):
    plastic = rs.random() < 0.5 if plastic is None else plastic
    if plastic:
        c = rs.choice([(0.6, 0.08, 0.05), (0.75, 0.55, 0.05), (0.1, 0.25, 0.5), (0.2, 0.35, 0.15)])
        o = cube("pcrate", 0.4, 0.6, 0.3, MAT["plastic"], bevel=0.015, color=c)
        objs = [o]
        for k in range(4):   # kulp delikleri / kaburga
            objs.append(cube("rib", 0.41, 0.02, 0.26, MAT["plastic"], loc=(0, -0.22 + k * 0.15, 0.02), color=tuple(x * 0.7 for x in c)))
        return Piece(objs, 0.3, 0.15, "metal", fall="slide")
    o = cube("crate", 0.5, 0.65, 0.42, MAT["wood2"], bevel=0.01, color=wood_tint(rs))
    s1 = cube("strap", 0.52, 0.04, 0.44, MAT["iron"], loc=(0, 0.2, -0.01))
    s2 = cube("strap", 0.52, 0.04, 0.44, MAT["iron"], loc=(0, -0.2, -0.01))
    return Piece([o, s1, s2], 0.42, 0.21, "wood", fall="slide")


def jerry_p(rs):
    c = rs.choice([(0.25, 0.3, 0.16), (0.55, 0.1, 0.07)])
    o = cube("jerry", 0.17, 0.35, 0.46, MAT["paint"], bevel=0.02, color=c)
    h = cube("jh", 0.05, 0.16, 0.05, MAT["paint"], loc=(0, 0.05, 0.46), color=c)
    return Piece([o, h], 0.5, 0.09, "metal", fall="slide")


def chair_p(rs):
    c = rs.choice(PAINT_COLS)
    objs = [cube("seat", 0.42, 0.42, 0.04, MAT["plastic"], loc=(0, 0, 0.42), color=c),
            cube("back", 0.04, 0.42, 0.42, MAT["plastic"], loc=(-0.2, 0, 0.46), rot=(0, -0.12, 0), color=c)]
    for sx in (-0.18, 0.18):
        for sy in (-0.18, 0.18):
            objs.append(cube("leg", 0.025, 0.025, 0.42, MAT["iron"], loc=(sx, sy, 0)))
    return Piece(objs, 0.9, 0.2, "metal")


_BAG = []


def bag_mesh(rs):
    """Yarı dolu, buruşuk, dikişli kum torbası: 8 kalıp."""
    if not _BAG:
        for k in range(8):
            U, T = np.meshgrid(np.linspace(-1, 1, 32), np.linspace(0, 1, 27), indexing="ij")
            a = 2 * np.pi * T
            prof = np.clip(1 - np.abs(U) ** 5, 0, 1) ** 0.5
            w = 0.18 * (0.6 + 0.4 * prof); h = 0.092 * prof + 0.012
            ca, sa = np.cos(a), np.sin(a)
            sq = (np.abs(ca) ** 3 + np.abs(sa) ** 3) ** (-1 / 3)
            nz = fbm(U * 2.0 + k * 7, ca + 3 + sa, 1.6, 4, 60 + k) - 0.5
            fold = 0.05 * np.sin(U * 16 + 3 * ca + k) * np.clip(np.abs(U) * 1.6 - 0.6, 0, 1)
            Y = ca * sq * w * (1 + nz * 0.24 + fold)
            Z = h + sa * sq * h * (1 + nz * 0.4 + fold) - 0.016 * (1 - U ** 2) * (sa > 0)
            X = U * 0.3 * (1 + 0.03 * nz)
            id_ = np.arange(X.size).reshape(X.shape)
            f = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4)
            o = raw_mesh("bagproto", np.stack([X, Y, Z], -1).reshape(-1, 3), f, BAGS[0], None, True)
            _BAG.append(o.data); o.data.use_fake_user = True
            bpy.data.objects.remove(o)
    return rs.choice(_BAG)


def bag_p(rs, flat=None):
    """Torba: uzun ekseni x (hatta dik, "kafa" örgüsü); rz=90° ile hat boyunca."""
    o = bpy.data.objects.new("bag", bag_mesh(rs))
    o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = rs.choice(BAGS)
    k = rs.uniform(0.94, 1.08)
    o.scale = (k, k * rs.uniform(0.94, 1.08), (flat or rs.uniform(0.88, 1.08)))
    o.rotation_euler = (0, 0, math.pi if rs.random() < 0.5 else 0)
    return Piece([o], 0.17, 0.0, "sand", fall="slide")


_WORN = set()


def weather(name, lib):
    """Taranmış modeli yılların kirine uydur: doygunluğu ve parlaklığı düşür, üstüne toz lekesi."""
    if name in _WORN:
        return
    _WORN.add(name)
    for o in lib.objects:
        for ms in o.material_slots:
            mt = ms.material
            if mt is None or mt.get("worn"):
                continue
            mt["worn"] = 1
            nt = mt.node_tree
            bs = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
            if bs is None or not bs.inputs["Base Color"].is_linked:
                continue
            src = bs.inputs["Base Color"].links[0].from_socket
            hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.62; hs.inputs["Value"].default_value = 0.8
            nt.links.new(src, hs.inputs["Color"])
            nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4.0; nz.inputs["Detail"].default_value = 7.0; nz.inputs["Roughness"].default_value = 0.65
            nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], nz.inputs["Vector"])
            mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.48; mr.inputs["From Max"].default_value = 0.7; mr.inputs["To Max"].default_value = 0.6
            nt.links.new(nz.outputs["Fac"], mr.inputs[0])
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[7].default_value = (0.13, 0.1, 0.075, 1)
            nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(hs.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], bs.inputs["Base Color"])


def mdl(name, rs, rot=0.0, scale=1.0, tilt=(0.0, 0.0), dz=0.0, part=None, height=0.5, lie=0.2, kind="metal", fall="slide"):
    """Taranmış model (Poly Haven) siper parçası olarak."""
    lib, size = model_lib(name, part)
    weather(name, lib)
    o = bpy.data.objects.new(name, None)
    o.instance_type = "COLLECTION"; o.instance_collection = lib
    o.rotation_euler = (tilt[0], tilt[1], -rot); o.scale = (scale,) * 3; o.location = (0, 0, dz)
    return Piece([o], height, lie, kind, fall)


def hull_mesh(rs, s, mat, flat=0.7, n=14):
    """Kırık taş/beton topağı: rastgele noktaların dış kabuğu, köşeleri yontuk."""
    bm = bmesh.new()
    for _ in range(n):
        v = Vector((rs.gauss(0, 1), rs.gauss(0, 1), rs.gauss(0, 1))).normalized() * rs.uniform(0.7, 1.0)
        bm.verts.new((v.x * s, v.y * s * 0.8, v.z * s * flat))
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=list(set(g for g in r["geom_interior"] if isinstance(g, bmesh.types.BMVert))), context="VERTS")
    o = mesh_obj("rock", bm, mat)
    md = o.modifiers.new("bv", "BEVEL"); md.width = s * 0.07; md.segments = 1
    return o


def shreds(rs, w, h, mat, color=None):
    """Bükülmüş, yırtık sac parçası."""
    ph = [rs.uniform(0, 6) for _ in range(4)]
    c = rs.uniform(0.1, 0.4)

    def f(u, v):
        e = 1 - 0.18 * abs(math.sin(u * 7 + ph[0])) * v
        return ((u - 0.5) * w * e, (v - 0.5) * h * (1 - 0.2 * abs(math.sin(v * 5 + ph[1])) * u), c * w * ((u - 0.5) ** 2 + 0.5 * (v - 0.4) ** 2) + 0.02 * math.sin(u * 6 + v * 5 + ph[2]))
    o = grid_obj("shred", 10, 8, f, mat)
    o.modifiers.new("s", "SOLIDIFY").thickness = 0.004
    if color:
        o.color = (*color, 1)
    return o


def jersey_p(rs, L=None):
    L = L or rs.uniform(1.1, 1.9)
    prof = [(-0.3, 0), (0.3, 0), (0.3, 0.08), (0.2, 0.3), (0.09, 0.8), (-0.09, 0.8), (-0.2, 0.3), (-0.3, 0.08)]
    bm = bmesh.new()
    a = [bm.verts.new((x, -L / 2, z)) for x, z in prof]
    b_ = [bm.verts.new((x, L / 2, z)) for x, z in prof]
    n = len(prof)
    bm.faces.new(a[::-1]); bm.faces.new(b_)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b_[j], b_[i]))
    # kırık köşe: üst uçlardan birini yont
    if rs.random() < 0.7:
        e = rs.choice((a, b_))
        for v in e:
            if v.co.z > 0.5:
                v.co.z -= rs.uniform(0.08, 0.3); v.co.y *= rs.uniform(0.85, 0.97)
    o = mesh_obj("jersey", bm, MAT["concrete2"])
    md = o.modifiers.new("bv", "BEVEL"); md.width = 0.015; md.segments = 2
    objs = [o]
    if rs.random() < 0.7:    # kırmızı-beyaz yansıtıcı şerit, solgun
        st = cube("stripe", 0.01, L * 0.8, 0.08, MAT["paint_old"], loc=(0.17, 0, 0.4), rot=(0, -0.22, 0), color=(0.55, 0.1, 0.07))
        objs.append(st)
    for _ in range(rs.randint(1, 3)):    # filiz demiri
        x0 = rs.uniform(-0.05, 0.05); y0 = rs.uniform(-L / 2 + 0.1, L / 2 - 0.1)
        pts = [(x0, y0, 0.6)]
        for k in range(4):
            pts.append((pts[-1][0] + rs.uniform(-0.08, 0.08), pts[-1][1] + rs.uniform(-0.06, 0.06), pts[-1][2] + rs.uniform(0.06, 0.12)))
        objs.append(curve_obj("rebar", pts, 0.007, MAT["rust"]))
    return Piece(objs, 0.8, 0.3, "concrete", fall="crack")


def block_p(rs):
    """Briket: iki gözlü."""
    o = cube("block", 0.19, 0.39, 0.19, MAT["block"], bevel=0.006, color=(1, 1, 1))
    holes = [cube("hole", 0.11, 0.13, 0.02, MAT["iron"], loc=(0, yy, 0.18)) for yy in (-0.095, 0.095)]
    return Piece([o] + holes, 0.19, 0.095, "concrete", fall="slide")


def plate_p(rs, w, h, mat=None, slit=False, color=None):
    """Zırh levhası: pahlı kenar, sıra sıra perçin, kaynak dikişi, isteğe bağlı mazgal yarığı ve ikaz şeridi."""
    m = mat or rs.choice(("s_steelplate", "s_green2", "paint", "s_rust2", "rust2", "s_steelplate"))
    c = color or rs.choice([(0.2, 0.24, 0.2), (0.26, 0.29, 0.31), (0.32, 0.3, 0.26), (0.17, 0.22, 0.27)])
    objs = []
    if slit:       # iki parça + ara: gerçek yarık
        z0 = h * 0.62
        objs.append(cube("plate", 0.022, w, z0, MAT[m], bevel=0.004, color=c))
        objs.append(cube("plate", 0.022, w, h - z0 - 0.09, MAT[m], bevel=0.004, loc=(0, 0, z0 + 0.09), color=c))
        for yy in (-w / 2 + 0.07, w / 2 - 0.07):
            objs.append(cube("slitside", 0.03, 0.14, 0.13, MAT[m], loc=(0, yy, z0 - 0.02), color=c))
        objs.append(cube("slitback", 0.01, w * 0.9, 0.12, MAT["s_black"], loc=(-0.03, 0, z0 - 0.01)))
        objs.append(cube("slitlip", 0.05, w * 0.76, 0.014, MAT["s_rust2"], loc=(0.03, 0, z0 + 0.09)))
    else:
        objs.append(cube("plate", 0.022, w, h, MAT[m], bevel=0.004, jag=0.07 if rs.random() < 0.3 else 0, rs=rs, color=c))
    bm = bmesh.new()
    st = 0.14
    pts = [(-w / 2 + 0.05, z) for z in np.arange(0.06, h - 0.03, st)] + [(w / 2 - 0.05, z) for z in np.arange(0.06, h - 0.03, st)]
    pts += [(y, zz) for y in np.arange(-w / 2 + 0.05 + st, w / 2 - 0.1, st) for zz in (0.05, h - 0.05)]
    for y, z in pts:
        r = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=0.017)
        bmesh.ops.translate(bm, verts=r["verts"], vec=(0.011, y, z))
    objs.append(mesh_obj("rivets", bm, MAT["s_rust2"], True))
    if rs.random() < 0.6:      # köşebent takviye
        zz = rs.uniform(0.25, h - 0.2)
        objs.append(cube("brace", 0.05, w * 0.98, 0.05, MAT["s_rust2"], loc=(0.02, 0, zz)))
    if rs.random() < 0.3:      # sarı-siyah ikaz şeridi (solgun)
        n = int(w / 0.12)
        for k in range(n):
            objs.append(cube("haz", 0.004, 0.058, 0.12, MAT["paint_old"], loc=(0.0125, -w / 2 + 0.08 + k * 0.12, h * 0.2), rot=(0.5, 0, 0), color=(0.62, 0.42, 0.03) if k % 2 == 0 else (0.02, 0.02, 0.02)))
    return Piece(objs, h, 0.015, "metal")


def container_panel_p(rs, w, h):
    c = rs.choice([(0.18, 0.28, 0.42), (0.5, 0.13, 0.08), (0.25, 0.32, 0.2), (0.55, 0.42, 0.15)])
    o = corr_sheet(w, h, MAT["paint"], rs, pitch=0.28, amp=0.035, bend=rs.uniform(-0.05, 0.05), dents=rs.randint(2, 5), color=c)
    return Piece([o], h, 0.04, "metal")


def ibeam_p(rs, h):
    m = MAT["darkiron"]
    objs = [cube("web", 0.012, 0.12, h, m, jag=0.06, rs=rs)]
    for yy in (-0.06, 0.06):
        objs.append(cube("flange", 0.12, 0.012, h, m, loc=(0, yy, 0), jag=0.06, rs=rs))
    return Piece(objs, h, 0.06, "metal")


def rail_p(rs, L):
    m = MAT["rust"]
    objs = [cube("rhead", 0.07, L, 0.045, m, loc=(0, 0, 0.11)), cube("rweb", 0.018, L, 0.1, m, loc=(0, 0, 0.015)),
            cube("rfoot", 0.13, L, 0.015, m)]
    return Piece(objs, 0.16, 0.07, "metal", fall="slide")


def hedgehog_p(rs):
    """Tanksavar kirpisi: birbirine kaynaklı üç köşebent profil."""
    objs = []
    for (rx, ry) in ((0.95, 0), (-0.95, 0), (0, 0.95)):
        for dx, dy, sx, sy in ((0, 0, 0.13, 0.016), (-0.057, 0.057, 0.016, 0.13)):
            o = cube("hh", sx, sy, 1.55, MAT["darkiron"], loc=(0, 0, 0))
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.translate(bm, verts=bm.verts, vec=(dx, dy, -0.775))
            bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(0.785, 3, "Z"))
            bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.55))
            bm.to_mesh(o.data); bm.free()
            objs.append(o)
    objs.append(cube("gusset", 0.2, 0.2, 0.02, MAT["darkiron"], loc=(0, 0, 0.56), rot=(0.3, 0.3, 0.4)))
    return Piece(objs, 1.1, 0.35, "metal", fall="none")


def fence_p(rs, w, h):
    """Tel örgü pano: boru çerçeve + tel ızgara (arkası görünür), ezik."""
    m = MAT["paint_old"]
    c = (0.5, 0.5, 0.48)

    def f(u, v):
        return (0.05 * math.sin(u * 3.1 + v * 2) * rs.uniform(0.5, 1), -w / 2 + w * u, h * v)
    objs = [grid_obj("mesh", 8, 6, f, MAT["fence"])]
    objs += [cube("ft", 0.035, w, 0.035, m, loc=(0, 0, h), color=c), cube("fb", 0.035, w, 0.035, m, color=c),
             cube("fl", 0.035, 0.035, h, m, loc=(0, -w / 2, 0), color=c), cube("fr", 0.035, 0.035, h, m, loc=(0, w / 2, 0), color=c)]
    return Piece(objs, h, 0.03, "metal")


def tarp_p(rs, w, h):
    """Örtü/branda: dalgalı, sarkık."""
    c = rs.choice([(0.18, 0.3, 0.5), (0.3, 0.33, 0.22), (0.45, 0.4, 0.3), (0.55, 0.2, 0.12)])
    ph = [rs.uniform(0, 6) for _ in range(4)]

    def f(u, v):
        x = 0.06 * math.sin(u * 9 + ph[0]) * (1 - v) + 0.04 * math.sin(v * 7 + ph[1]) + 0.1 * (1 - v) ** 2
        return (x, -w / 2 + w * u, h * v - 0.08 * math.sin(u * math.pi) * v)
    o = grid_obj("tarp", 18, 10, f, MAT["tarp"])
    o.color = (*c, 1)
    return Piece([o], h, 0.02, "wood")


def wire_tangle_p(rs, L):
    """Elle sarılmış dikenli tel yumağı."""
    objs = []
    pts = []
    for k in range(60):
        t = k / 59
        a = t * rs.uniform(18, 26)
        pts.append((0.15 * math.cos(a) + rs.uniform(-0.04, 0.04), -L / 2 + L * t, 0.15 + 0.13 * math.sin(a) + rs.uniform(-0.04, 0.04)))
    objs.append(curve_obj("tangle", pts, 0.003, MAT["wire"]))
    for k in range(0, 60, 3):
        x, y, z = pts[k]
        objs.append(cube("barb", 0.03, 0.006, 0.006, MAT["wire"], loc=(x, y, z), rot=(rs.uniform(0, 3), rs.uniform(0, 3), rs.uniform(0, 3))))
    return Piece(objs, 0.3, 0.15, "metal", fall="slide")


def rebar_p(rs):
    pts = [(0, 0, 0)]
    for k in range(5):
        pts.append((pts[-1][0] + rs.uniform(-0.1, 0.1), pts[-1][1] + rs.uniform(-0.08, 0.08), pts[-1][2] + rs.uniform(0.12, 0.25)))
    return Piece([curve_obj("rebar", pts, 0.008, MAT["rust"])], pts[-1][2], 0.01, "metal")

# ------------------------------------------------------------------ demiryolu malzemesi (Eskişehir siperi)
MAT["creosote"] = pbr("creosote", "rough_wood", 1.1, (0.50, 0.42, 0.35), objtint=True, bump=1.0, grime=0.5)      # katranlı travers
MAT["railrust"] = pbr("railrust", "rusty_metal_02", 0.55, (0.34, 0.255, 0.215), metal=0.45, bump=0.6, grime=0.35)      # ray gövdesi: koyu pas
MAT["railtop"] = pbr("railtop", "rusty_metal_02", 0.7, (0.55, 0.50, 0.47), metal=0.55, rough_mul=0.75, bump=0.4)       # rayın ezilmiş parlak üstü
OXIDE = [(0.33, 0.13, 0.085), (0.30, 0.115, 0.08), (0.27, 0.12, 0.09), (0.31, 0.14, 0.10), (0.34, 0.12, 0.08), (0.24, 0.25, 0.24)]      # yük vagonu: oksit kırmızısı, tek tük gri


def lathe(name, prof, mat, seg=36, axis="y"):
    """(yarıçap, eksen) kesitini döndürür."""
    bm = bmesh.new(); rings = []
    for r, t in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), t, r * math.sin(2 * math.pi * k / seg))) for k in range(seg)])
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    for r in (rings[0], rings[-1]):
        if (r[0].co - r[seg // 2].co).length > 1e-4:
            bm.faces.new(r)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, mat, True)
    if hasattr(o.data, "set_sharp_from_angle"):
        o.data.set_sharp_from_angle(angle=math.radians(35))
    return o


def rail_mesh(name, L, along="y", tip=0.0):
    """Vinyol ray: mantar baş, gövde, taban. along 'z' ise dikine durur; tip>0: şaloma ile verev kesilmiş uç."""
    pr = [(-0.062, 0.0), (0.062, 0.0), (0.062, 0.010), (0.012, 0.026), (0.009, 0.100), (0.033, 0.112), (0.034, 0.138), (0.026, 0.148),
          (-0.026, 0.148), (-0.034, 0.138), (-0.033, 0.112), (-0.009, 0.100), (-0.012, 0.026), (-0.062, 0.010)]
    bm = bmesh.new(); e = []
    for end in (0, 1):
        vs = []
        for x, h in pr:
            t = L * end - (tip * (1 - h / 0.148) if end else 0.0)
            vs.append(bm.verts.new((x, t - L / 2, h) if along == "y" else (h - 0.074, x, t)))
        e.append(vs)
    n = len(pr)
    for k in range(n):
        bm.faces.new((e[0][k], e[0][(k + 1) % n], e[1][(k + 1) % n], e[1][k]))
    bm.faces.new(e[0]); bm.faces.new(e[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, MAT["railrust"])
    top = None
    if along == "y":
        top = cube("railshine", 0.050, L - 0.002, 0.0025, MAT["railtop"], loc=(0, 0, 0.1475))
    return [o] + ([top] if top else [])


def sleeper_p(rs, L, stand=False):
    """Katranlı ahşap travers: yarılmış uçlar, üstünde seletler ve tirfonlar. stand: dikine (z boyunca)."""
    w, h = rs.uniform(0.225, 0.255), rs.uniform(0.145, 0.165)
    g = rs.uniform(0.75, 1.25); c = (g, g * rs.uniform(0.92, 1.0), g * rs.uniform(0.84, 0.96), 1)
    objs = []
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) > 0.5], cuts=7)
    for v in bm.verts:
        v.co.x = v.co.x * w + rs.uniform(-0.007, 0.007); v.co.z = (v.co.z + 0.5) * h + rs.uniform(-0.006, 0.006); v.co.y = v.co.y * L + (rs.uniform(-0.018, 0.018) if abs(v.co.y) > 0.49 else 0)
    o = mesh_obj("sleeper", bm, MAT["creosote"]); md = o.modifiers.new("bv", "BEVEL"); md.width = 0.012; md.segments = 2; md.angle_limit = 0.9; o.color = c
    objs.append(o)
    for s in (-1, 1):       # uçtaki kuruma çatlakları
        for _ in range(rs.randint(1, 3)):
            objs.append(cube("crack", rs.uniform(0.004, 0.009), rs.uniform(0.10, 0.42), 0.004, MAT["s_black"], loc=(rs.uniform(-w * 0.35, w * 0.35), s * (L / 2 - 0.12), h - 0.001), rot=(0, 0, rs.uniform(-0.05, 0.05))))
        objs.append(cube("crackv", 0.007, 0.006, h * rs.uniform(0.5, 0.9), MAT["s_black"], loc=(rs.uniform(-w * 0.3, w * 0.3), s * (L / 2 + 0.004), 0.004), rot=(0, rs.uniform(-0.25, 0.25), 0)))
    for y in ((-0.72, 0.72) if L > 1.9 else (rs.uniform(-0.25, 0.25) * L,)):
        if rs.random() < 0.8:
            objs.append(cube("selet", 0.17, 0.30, 0.016, MAT["rust"], bevel=0.003, loc=(0, y, h - 0.002)))
            for a, b in ((-0.055, -0.11), (0.055, 0.11), (-0.055, 0.11), (0.055, -0.11)):
                if rs.random() < 0.75:
                    objs.append(cyl("tirfon", 0.017, 0.026, MAT["darkiron"], seg=6, loc=(a, y + b, h + 0.012)))
    if stand:
        for o in objs:
            o.matrix_basis = Matrix(((0, 0, 1, -h / 2), (1, 0, 0, 0), (0, 1, 0, L / 2), (0, 0, 0, 1))) @ o.matrix_basis
    return Piece(objs, L if stand else h, h / 2, "wood")


def railbar_p(rs, L):
    """Yatay ray parçası."""
    return Piece(rail_mesh("raily", L), 0.148, 0.07, "metal", fall="slide")


def railpost_p(rs, h, tip=0.0):
    """Dikine çakılmış ray kazık; tip: verev kesik sivri uç."""
    return Piece(rail_mesh("railz", h, "z", tip), h, 0.07, "metal")


def wheelset_p(rs):
    """Vagon teker takımı: budenli iki teker, aks, muylular. Aks hat boyunca (y) uzanır; tekerler yere basar."""
    R = 0.44
    pr = [(0.10, -0.095), (0.115, -0.088), (0.118, -0.05), (0.145, -0.030), (0.30, 0.004), (0.355, 0.000), (0.365, -0.052), (0.375, -0.060), (R - 0.010, -0.060), (R, -0.050), (R + 0.004, 0.030),
          (R + 0.012, 0.042), (R + 0.032, 0.052), (R + 0.034, 0.064), (R + 0.020, 0.074), (0.375, 0.074), (0.365, 0.066), (0.352, 0.032), (0.30, 0.030), (0.145, 0.060), (0.118, 0.085), (0.10, 0.088)]
    objs = []
    gauge = 0.60           # tekerler arası kısaltılmış: siperin bir bölümüne sığar
    for s in (-1, 1):
        w = lathe("wheel", [(r, -t * s) for r, t in pr], MAT["darkiron"], 44); w.location = (0, s * gauge, R + 0.03); objs.append(w)
        t = lathe("tread", [(R - 0.002, s * 0.046), (R + 0.0015, s * 0.044), (R + 0.0052, -s * 0.028), (R + 0.001, -s * 0.030)], MAT["railtop"], 44); t.location = (0, s * gauge, R + 0.03); objs.append(t)
        j = lathe("journal", [(0.0, s * 0.0), (0.062, s * 0.0), (0.062, s * 0.16), (0.074, s * 0.165), (0.074, s * 0.19), (0.0, s * 0.19)], MAT["railtop"], 20); j.location = (0, s * (gauge + 0.085), R + 0.03); objs.append(j)
    a = lathe("axle", [(0.0, -gauge), (0.088, -gauge), (0.088, -gauge * 0.8), (0.074, -gauge * 0.6), (0.074, gauge * 0.6), (0.088, gauge * 0.8), (0.088, gauge), (0.0, gauge)], MAT["rust"], 22)
    a.location = (0, 0, R + 0.03); objs.append(a)
    return Piece(objs, 2 * R, 0.25, "metal", fall="none")


def wagonside_p(rs, w, h, kind="plank", color=None):
    """Yük vagonunun yan duvarından kesilmiş pano: boyalı ahşap lata ya da pres nervürlü sac; U demir çerçeve, dikmeler, perçin."""
    c = color or rs.choice(OXIDE)
    objs = []; nd = max(1, int(round(w / 0.62)))
    if kind == "plank":
        z = 0.05
        m = max(c)
        c2 = lambda k: tuple(min(1.0, (q / m * 0.92 + 0.04) * k) for q in c)       # ahşabın kendi dokusu üstünde solmuş boya
        while z < h - 0.06:
            b = min(rs.uniform(0.135, 0.155), h - 0.05 - z)
            if rs.random() > 0.05:
                k = rs.uniform(0.75, 1.2)
                objs.append(cube("lata", 0.028, w - rs.uniform(0.01, 0.03), b - 0.006, MAT["wood2"] if rs.random() < 0.18 else MAT["wood4"], bevel=0.004, loc=(rs.uniform(-0.003, 0.003), 0, z), color=c2(k)))
            z += b
    else:
        objs.append(cube("sac", 0.010, w, h, MAT["paint"], bevel=0.002, color=c))
        n = max(2, int(w / 0.30))
        for k in range(n):       # pres nervürler
            y = -w / 2 + (k + 0.5) * w / n
            objs.append(cube("nervur", 0.036, 0.085, h - 0.24, MAT["paint"], bevel=0.015, seg=3, loc=(0.012, y, 0.12), color=c))
    fc = tuple(q * 0.8 for q in c)
    for zz, hh in ((0.0, 0.075), (h - 0.07, 0.07)):          # alt ve üst kuşak
        objs.append(cube("kusak", 0.055, w, hh, MAT["paint"], bevel=0.005, loc=(0.03, 0, zz), color=fc))
    bm = bmesh.new()
    for k in range(nd + 1):
        y = -w / 2 + 0.045 + k * (w - 0.09) / nd
        objs.append(cube("dikme", 0.012, 0.085, h - 0.02, MAT["paint"], loc=(0.034, y, 0.01), color=fc))
        for s in (-1, 1):
            objs.append(cube("dikmey", 0.052, 0.009, h - 0.02, MAT["paint"], loc=(0.052, y + s * 0.022, 0.01), color=fc))
        for q in np.arange(0.10, h - 0.05, 0.15):
            for s in (-1, 1):
                r = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=0.0125); bmesh.ops.translate(bm, verts=r["verts"], vec=(0.041, y + s * 0.034, q))
    objs.append(mesh_obj("rivets", bm, MAT["s_rust2"], True))
    if w > 0.9 and rs.random() < 0.7:       # çapraz gergi
        a = math.atan2(w - 0.16, h - 0.16) * rs.choice((-1, 1)); L = math.hypot(w - 0.16, h - 0.16)
        o = cube("gergi", 0.010, 0.060, L, MAT["paint"], loc=(0.047, math.sin(a) * L / 2, 0.08), rot=(a, 0, 0), color=fc); objs.append(o)
    return Piece(objs, h, 0.05, "wood" if kind == "plank" else "metal")


def buffer_p(rs):
    """Vagon tamponu: kovan, mil, yassı tabla (x yönüne bakar)."""
    o = lathe("tampon", [(0.0, 0.0), (0.14, 0.0), (0.14, 0.03), (0.095, 0.04), (0.085, 0.30), (0.05, 0.31), (0.05, 0.44), (0.20, 0.455), (0.215, 0.47), (0.205, 0.50), (0.0, 0.515)], MAT["darkiron"], 30)
    o.rotation_euler = (0, 0, -math.pi / 2); o.location = (0, 0, 0.21)
    return Piece([o], 0.42, 0.2, "metal", fall="slide")
