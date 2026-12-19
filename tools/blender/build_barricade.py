"""Son Tren: Haydarpaşa — siper parçaları: 5 kademe x 4 hasar aşaması x 6 çeşit, ayrıca dikenli tel hattı.

Kıyamet sonrası, elde ne varsa üst üste yığılarak kurulmuş siperler. Hiçbir segment bir öncekinin kopyası değildir:
Kademe 0 hurda yığını (varil, buzdolabı, araba kapısı, oluklu sac, palet, lastik, karyola, levha, dikenli tel),
1 tahta perde (eğri kazıklar, boyu tutmayan kalaslar, yamalar, sivri kazıklar),
2 kum torbası (çuval, beyaz/yeşil polipropilen torbalar, oluklu sac istinat, yırtık torbadan dökülen kum),
3 beton (kırık New Jersey bariyerleri, düzensiz briket duvar, filiz demirleri),
4 çelik (yamalı kaynaklı levhalar, konteyner sacı, I-profil, ray, tanksavar kirpisi).
Her segmentin altında uçlarda incelerek komşusuna karışan toprak/moloz seti ve üstünde ufak döküntü vardır.
Hasar 0 sağlam, 1 hasarlı, 2 ağır hasarlı, 3 yıkık (yerde enkaz).
Çıktı: assets/barricade/barricade.png (atlas) + barricade.json (kare dikdörtgenleri, çapa noktası).

Kullanım: python build_barricade.py --out assets/barricade [--scale 2.0] [--samples 40] [--only hurda_0]
"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("SONTREN_ROT", "-40")   # ön sahne: daha yatay bakış (üs -30 kalır)
from common import *
from common import _tex_layer, _grime

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--scale", type=float, default=2.0)
ap.add_argument("--samples", type=int, default=40)
ap.add_argument("--only", default="")
ap.add_argument("--variants", type=int, default=6)
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(args.out, exist_ok=True)
SEG = 2.3            # segment boyu (m), hat boyunca (yerel y)
HS = SEG / 2
TIERS = ["hurda", "tahta", "kum", "beton", "celik"]
STAGES = 4
VARIANTS = args.variants
WIRE_VARIANTS = 3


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
    paint = b.mix(1.0, oi.outputs["Color"], (1, 1, 1))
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
    c = rs.choice([(0.45, 0.43, 0.38), (0.4, 0.38, 0.33), (0.42, 0.4, 0.34)])
    W, D, Hh = 0.62, 0.66, 1.55
    objs = [cube("fridge", D, W, Hh, MAT["paint"], bevel=0.03, color=c)]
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


def bag_p(rs, mat=None, flat=None):
    m = mat or rs.choices(("hessian", "poly", "green"), (0.7, 0.16, 0.14))[0]
    flat = flat or rs.uniform(0.85, 1.1)
    L = rs.uniform(0.56, 0.66)
    o = cube("bag", L, 0.35 * rs.uniform(0.92, 1.08), 0.19 * flat, MAT[m])
    bv = o.modifiers.new("bv", "BEVEL"); bv.width = 0.035; bv.segments = 1
    md = o.modifiers.new("s", "SUBSURF"); md.levels = 2; md.render_levels = 2
    cast = o.modifiers.new("c", "CAST"); cast.factor = 0.08
    dis = o.modifiers.new("d", "DISPLACE"); tex = bpy.data.textures.new("t", "CLOUDS"); tex.noise_scale = rs.uniform(0.08, 0.16)
    dis.texture = tex; dis.strength = 0.03; dis.texture_coords = "GLOBAL"
    for p in o.data.polygons:
        p.use_smooth = True
    g = rs.uniform(0.75, 1.1)
    o.color = (g, g * rs.uniform(0.95, 1.02), g * rs.uniform(0.88, 1.0), 1)
    objs = [o]
    # bağ ucu (büzülmüş ağız)
    objs.append(cube("tie", 0.07, 0.2, 0.12, MAT[m], loc=(L / 2 + 0.02, 0, 0.03), color=o.color))
    return Piece(objs, 0.19 * flat, 0.0, "sand", fall="slide")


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


def plate_p(rs, w, h, mat=None):
    m = mat or rs.choice(("steel", "steel", "rust", "rust2", "shutter"))
    o = cube("plate", 0.025, w, h, MAT[m], bevel=0.004, jag=0.08 if rs.random() < 0.3 else 0, rs=rs)
    objs = [o]
    # kaynak dikişi / perçin
    for zz in (0.08, h - 0.1):
        for yy in (-w / 2 + 0.06, w / 2 - 0.06):
            objs.append(cube("rivet", 0.02, 0.035, 0.035, MAT["iron"], loc=(0.015, yy, zz)))
    if rs.random() < 0.5:
        objs.append(cube("weld", 0.012, 0.03, h * 0.9, MAT["rust"], loc=(0.014, rs.choice((-1, 1)) * (w / 2 - 0.01), h * 0.05)))
    return Piece(objs, h, 0.015, "metal")


def container_panel_p(rs, w, h):
    c = rs.choice([(0.18, 0.28, 0.42), (0.5, 0.13, 0.08), (0.25, 0.32, 0.2), (0.55, 0.42, 0.15)])
    o = corr_sheet(w, h, MAT["paint"], rs, pitch=0.28, amp=0.035, bend=rs.uniform(-0.05, 0.05), dents=rs.randint(2, 5), color=c)
    return Piece([o], h, 0.04, "metal")


def ibeam_p(rs, h):
    m = MAT[rs.choice(("rust", "rust2"))]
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
    objs = []
    m = MAT[rs.choice(("rust", "rust2"))]
    for (rx, ry) in ((0.95, 0), (-0.95, 0), (0, 0.95)):
        o = cube("hh", 0.12, 0.12, 1.5, m)
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -0.75))
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(ry, 3, "Y"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.55))
        bm.to_mesh(o.data); bm.free()
        objs.append(o)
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


# ------------------------------------------------------------------ zemin seti ve döküntü
def berm_h(x, y, ph):
    """Siper dibindeki toprak/moloz setinin yüksekliği (m). Uçlarda incelir: komşu segmentle karışır."""
    prof = max(0.0, 1.0 - ((x - 0.05) / 0.85) ** 2) ** 1.2
    ay = abs(y)
    taper = 1.0 if ay < HS - 0.1 else max(0.0, 1.0 - (ay - (HS - 0.1)) / 0.45)
    taper = taper * taper * (3 - 2 * taper)
    wob = 1 + 0.25 * math.sin(y * 3.1 + ph[0]) + 0.15 * math.sin(y * 7.3 + ph[1]) + 0.12 * math.sin(x * 6 + y * 4 + ph[2])
    return 0.3 * prof * taper * wob


def build_berm(coll, rs, stage):
    ph = [rs.uniform(0, 6.28) for _ in range(3)]
    x0, x1 = -0.85, 0.98
    y0, y1 = -HS - 0.4, HS + 0.4
    NU, NV = 30, 48

    def f(u, v):
        x = x0 + (x1 - x0) * u
        y = y0 + (y1 - y0) * v
        return (x, -y, berm_h(x, y, ph) - 0.012)
    o = grid_obj("berm", NU, NV, f, MAT["berm"])
    fa = o.data.attributes.new("fade", "FLOAT", "POINT")
    vals = []
    for i in range(NU + 1):
        for j in range(NV + 1):
            u, v = i / NU, j / NV
            ex = min(u, 1 - u) / 0.3
            ey = min(v, 1 - v) / 0.16
            vals.append(max(0.0, min(1.0, min(ex, ey))))
    fa.data.foreach_set("value", vals)
    coll.objects.link(o)
    # ufak döküntü: tuğla, briket parçası, taş, teneke, şişe, kağıt, paçavra, boş kovan, kıymık
    n = 34 + stage * 8
    for i in range(n):
        x = rs.uniform(-0.7, 0.85)
        y = rs.uniform(-HS - 0.2, HS + 0.2)
        z = berm_h(x, y, ph)
        kind = rs.choices(("brick", "chunk", "stone", "can", "bottle", "paper", "rag", "casing", "splinter", "tirebit"),
                          (3, 4, 5, 2, 0.6, 0.8, 1, 3, 3, 1))[0]
        rz = rs.uniform(0, 6.28)
        if kind == "brick":
            ob = cube("brick", rs.uniform(0.1, 0.22), 0.1, 0.06, MAT["brick"], bevel=0.005, jag=0.03, rs=rs, rot=(rs.uniform(-0.3, 0.3), rs.uniform(-0.3, 0.3), rz))
        elif kind == "chunk":
            s = rs.uniform(0.05, 0.18)
            ob = cube("chunk", s, s * rs.uniform(0.6, 1.3), s * rs.uniform(0.4, 0.9), MAT["concrete"], bevel=0.008, jag=s * 0.5, rs=rs,
                      rot=(rs.uniform(0, 1), rs.uniform(0, 1), rz))
        elif kind == "stone":
            s = rs.uniform(0.03, 0.09)
            ob = cube("stone", s, s, s * 0.7, MAT["block"], bevel=s * 0.4, seg=2, rot=(rs.uniform(0, 1), rs.uniform(0, 1), rz))
        elif kind == "can":
            lying = rs.random() < 0.7
            ob = cyl("can", 0.033, 0.12, MAT["paint"], seg=10, rot=(1.5708 if lying else 0, 0, rz), color=rs.choice(PAINT_COLS))
            z += 0.03 if lying else 0
        elif kind == "bottle":
            ob = cyl("bottle", 0.035, 0.24, MAT["bottle"], seg=10, rot=(1.5708, 0, rz))
            z += 0.035
        elif kind == "paper":
            ob = cube("paper", 0.2, 0.28, 0.003, MAT["paper"], rot=(rs.uniform(-0.15, 0.15), rs.uniform(-0.15, 0.15), rz))
        elif kind == "rag":
            ob = cube("rag", rs.uniform(0.15, 0.35), rs.uniform(0.15, 0.3), 0.02, MAT["rag"], bevel=0.008, rot=(0, 0, rz),
                      color=rs.choice([(0.3, 0.25, 0.2), (0.2, 0.2, 0.25), (0.5, 0.45, 0.4)]))
        elif kind == "casing":
            ob = cyl("casing", 0.006, 0.045, MAT["brass"], seg=6, rot=(1.5708, 0, rz))
            z += 0.006
        elif kind == "splinter":
            ob = cube("splinter", rs.uniform(0.03, 0.07), rs.uniform(0.15, 0.45), 0.02, MAT["wood2"], rot=(0, 0, rz), color=wood_tint(rs))
        else:
            ob = cube("bit", rs.uniform(0.06, 0.14), rs.uniform(0.06, 0.14), 0.04, MAT["tire"], rot=(0, rs.uniform(-0.3, 0.3), rz))
        ob.location = (x, -y, z - 0.005)
        coll.objects.link(ob)
    return ph


# ------------------------------------------------------------------ kademe tasarımları
def spans(rs, lo, hi, wmin, wmax):
    """[lo, hi] aralığını düzensiz genişlikte parçalara böl: (merkez, genişlik) listesi."""
    out = []
    y = lo
    while y < hi - 0.05:
        w = min(rs.uniform(wmin, wmax), hi - y + 0.15)
        out.append((y + w / 2, w))
        y += w
    return out


def build_tier(tier, rs):
    """(Piece, pose) listesi. Yerel: x düşmana doğru (+), y hat boyunca, z yukarı; segment y ∈ [-HS, HS]
    (parçalar uçlardan biraz taşabilir: komşu segmentlerle iç içe geçsin)."""
    out = []
    J = lambda a: rs.uniform(-a, a)
    if tier == "hurda":
        # çekirdek: iri hurda bloklar (hepsi farklı türde, farklı genişlikte)
        for cy, w in spans(rs, -HS - 0.1, HS + 0.1, 0.45, 0.85):
            k = rs.choices(("tires", "drum", "drum2", "fridge", "pallet", "crates", "bed", "door"), (3.2, 3, 1.2, 0.35, 1.6, 1.4, 0.8, 1))[0]
            if k == "tires":
                for j in range(rs.randint(2, 5)):
                    out.append((tire_p(rs), (J(0.06), cy + J(0.06), j * 0.17, J(0.05), J(0.05), J(3))))
            elif k == "drum":
                out.append((drum_p(rs), (J(0.08), cy, 0, J(0.04), J(0.06), J(3))))
                if rs.random() < 0.4:
                    out.append((tire_p(rs), (J(0.05), cy + J(0.05), 0.88, 0, 0, J(3))))
            elif k == "drum2":     # yatık varil
                out.append((drum_p(rs), (0.1, cy - 0.44, 0.29, 1.5708, 0, J(0.3))))
            elif k == "fridge":
                out.append((fridge_p(rs), (-0.05, cy, 0, J(0.04), rs.uniform(-0.18, 0.05), J(0.25))))
            elif k == "pallet":
                out.append((pallet_p(rs), (J(0.05), cy, 0, J(0.1), rs.uniform(-0.2, 0.1), 1.5708 * rs.choice((0, 1)) + J(0.15))))
            elif k == "crates":
                for j in range(rs.randint(1, 3)):
                    out.append((crate_p(rs), (J(0.08), cy + J(0.08), j * 0.38, 0, 0, J(0.4))))
            elif k == "bed":
                out.append((bedframe_p(rs), (0.0, cy, 0, J(0.06), rs.uniform(-0.25, 0.0), J(0.1))))
            else:
                out.append((door_p(rs), (0.0, cy, 0, J(0.05), rs.uniform(-0.25, -0.05), J(0.2))))
        # ön katman: araba kapıları, oluklu sac, kalaslar siperin önüne dayalı
        for cy, w in spans(rs, -HS, HS, 0.4, 0.9):
            k = rs.choices(("cardoor", "sheet", "planks", "none", "sign"), (2, 3, 2, 1, 0.5))[0]
            lean = rs.uniform(-0.45, -0.2)
            if k == "cardoor":
                out.append((cardoor_p(rs), (0.45, cy, 0, J(0.1), lean, J(0.25))))
            elif k == "sheet":
                out.append((sheet_p(rs, rs.uniform(0.6, 1.1), rs.uniform(0.9, 1.5)), (0.42, cy, 0, J(0.08), lean, J(0.2))))
            elif k == "planks":
                for j in range(rs.randint(2, 4)):
                    out.append((plank_p(rs, rs.uniform(0.9, 1.7)), (0.42 + J(0.05), cy + J(w / 2), 0, J(0.25), lean + J(0.1), J(0.4))))
            elif k == "sign":
                out.append((sign_p(rs), (0.35, cy, 0, J(0.15), rs.uniform(-0.3, 0.1), J(0.6))))
        # arka destek: kalaslar, palet, branda
        for cy, w in spans(rs, -HS, HS, 0.6, 1.2):
            if rs.random() < 0.6:
                out.append((plank_p(rs, rs.uniform(1.2, 1.8)), (-0.55, cy, 0, J(0.15), rs.uniform(0.35, 0.6), J(0.3))))
        if rs.random() < 0.6:
            out.append((tarp_p(rs, rs.uniform(0.8, 1.3), rs.uniform(0.8, 1.2)), (0.25, rs.uniform(-0.6, 0.6), 0.05, 0, -0.15, J(0.2))))
        # tepe: dikenli tel, sandalye, lastik
        if rs.random() < 0.75:
            out.append((wire_tangle_p(rs, rs.uniform(1.2, 2.2)), (0.15, J(0.4), rs.uniform(0.75, 1.0), J(0.1), J(0.1), J(0.1))))
        if rs.random() < 0.5:
            out.append((chair_p(rs), (J(0.2), J(0.8), rs.uniform(0.8, 1.0), J(0.3), J(0.3), J(3))))
        for _ in range(rs.randint(0, 2)):
            out.append((jerry_p(rs) if rs.random() < 0.5 else crate_p(rs, True), (rs.uniform(-0.75, -0.4), J(HS), 0, 0, 0, J(3))))
    elif tier == "tahta":
        # eğri, boyu tutmayan kazıklar
        posts = []
        y = -HS - 0.05
        while y < HS + 0.05:
            h = rs.uniform(1.35, 1.9)
            posts.append(y)
            out.append((post_p(rs, h), (-0.08 + J(0.04), y, 0, J(0.06), J(0.08), J(0.2))))
            y += rs.uniform(0.45, 0.75)
        # yatay kalaslar: farklı boy, genişlik, ton; aralarda boşluk; bazıları eğik çakılmış
        z = rs.uniform(0.12, 0.25)
        while z < 1.55:
            yy = -HS - 0.15
            while yy < HS - 0.1:
                L = min(rs.uniform(0.7, 1.9), HS + 0.2 - yy)
                if rs.random() > 0.1:
                    w = rs.uniform(0.11, 0.24)
                    out.append((hplank_p(rs, L, w), (0.01 + J(0.015), yy + L / 2, z + w, J(0.07), J(0.03), J(0.05))))
                yy += L + rs.uniform(-0.1, 0.04)
            z += rs.uniform(0.15, 0.25)
        # yamalar: oluklu sac, kepenk, eski kapı, dikey tahtalar
        for cy, w in spans(rs, -HS, HS, 0.5, 1.0):
            k = rs.choices(("sheet", "shutter", "door", "vboards", "none"), (2, 1, 1, 2, 2))[0]
            if k == "sheet":
                out.append((sheet_p(rs, rs.uniform(0.6, 1.0), rs.uniform(0.6, 1.2)), (0.05, cy, rs.uniform(0, 0.4), J(0.1), J(0.08), J(0.1))))
            elif k == "shutter":
                out.append((plate_p(rs, rs.uniform(0.6, 0.9), rs.uniform(0.7, 1.1), "shutter"), (0.05, cy, rs.uniform(0.1, 0.5), J(0.06), J(0.06), J(0.06))))
            elif k == "door":
                out.append((door_p(rs), (0.06, cy, 0, J(0.06), J(0.08), J(0.1))))
            elif k == "vboards":
                for j in range(rs.randint(3, 6)):
                    out.append((plank_p(rs, rs.uniform(0.8, 1.6)), (0.05, cy - w / 3 + j * 0.16, 0, J(0.06), J(0.05), J(0.05))))
        # çapraz destekler arkada
        for cy, w in spans(rs, -HS, HS, 0.7, 1.2):
            out.append((plank_p(rs, rs.uniform(1.4, 1.9), 0.14), (-0.5, cy, 0, J(0.1), rs.uniform(0.45, 0.6), J(0.2))))
        # önde sivri kazıklar (düşmana eğik) ve dipte torba/lastik
        for cy, w in spans(rs, -HS, HS, 0.3, 0.6):
            if rs.random() < 0.55:
                out.append((stake_p(rs, rs.uniform(0.8, 1.3)), (0.4, cy, 0, J(0.25), rs.uniform(0.55, 0.85), J(0.4))))
        for cy, w in spans(rs, -HS, HS, 0.55, 0.75):
            k = rs.random()
            if k < 0.45:
                out.append((bag_p(rs), (0.28, cy, 0, 0, 0, 1.5708 + J(0.25))))
                if rs.random() < 0.5:
                    out.append((bag_p(rs), (0.28, cy + J(0.1), 0.17, 0, 0, 1.5708 + J(0.3))))
            elif k < 0.75:
                out.append((tire_p(rs), (0.32, cy, 0, 0, 0, J(3))))
    elif tier == "kum":
        # sütun sütun torba yığını: her sütunun yüksekliği farklı (tırtıklı üst hat), bazı yerlerde mazgal boşluğu
        cols = spans(rs, -HS - 0.25, HS + 0.25, 0.55, 0.68)
        gap = rs.randrange(len(cols))
        for ci, (cy, w) in enumerate(cols):
            nl = rs.choice((5, 6, 6, 7, 7, 8))
            sag = rs.uniform(-0.03, 0.0)
            for layer in range(nl):
                if ci == gap and layer >= nl - 2:
                    continue
                off = 0.3 if layer % 2 else 0.0
                rows = ((0, 0.2), (1, -0.17)) if layer < 4 else ((0, 0.12),)
                for row, xx in rows:
                    flat = rs.uniform(0.8, 1.05)
                    zz = layer * 0.165 + sag * layer
                    out.append((bag_p(rs, flat=flat), (xx + J(0.04), cy + (off - 0.15) * 0.5 + J(0.03), zz, J(0.07), J(0.07), J(0.15))))
        # arkada istinat: oluklu sac + kazık
        for cy, w in spans(rs, -HS, HS, 0.7, 1.1):
            if rs.random() < 0.75:
                out.append((sheet_p(rs, w, rs.uniform(0.9, 1.3)), (-0.42, cy, 0, J(0.05), rs.uniform(0.0, 0.12), J(0.06))))
            out.append((post_p(rs, rs.uniform(1.1, 1.5), 0.045), (-0.5, cy - w / 2, 0, J(0.05), J(0.08), 0)))
        # yırtık torbadan dökülmüş kum, yerdeki boş torba, kürek, kova
        for _ in range(rs.randint(1, 3)):
            out.append((bag_p(rs, flat=0.5), (rs.uniform(0.45, 0.7), J(HS), 0, J(0.2), J(0.2), J(3))))
        if rs.random() < 0.5:
            sh = cyl("shaft", 0.018, 1.1, MAT["wood3"], seg=8, color=wood_tint(rs))
            bl = cube("blade", 0.01, 0.22, 0.28, MAT["rust"], loc=(0, 0, -0.26))
            out.append((Piece([sh, bl], 1.1, 0.02, "wood"), (0.3, J(0.8), 0.28, J(0.2), rs.uniform(-0.45, -0.3), J(0.5))))
        if rs.random() < 0.6:
            out.append((jerry_p(rs), (rs.uniform(-0.8, -0.6), J(HS), 0, 0, 0, J(3))))
        if rs.random() < 0.5:
            out.append((crate_p(rs, False), (rs.uniform(-0.85, -0.65), J(HS), 0, 0, 0, J(0.5))))
    elif tier == "beton":
        # bir ya da iki parça New Jersey, farklı boy ve açı, arada ek yeri
        y = -HS - 0.1
        while y < HS - 0.2:
            L = min(rs.uniform(1.0, 1.8), HS + 0.25 - y)
            out.append((jersey_p(rs, L), (0.12 + J(0.06), y + L / 2, 0, 0, J(0.03), J(0.08))))
            y += L + rs.uniform(-0.05, 0.12)
        # arkada düzensiz briket duvar (eksik briketler, kaymış sıralar)
        for row in range(rs.randint(4, 7)):
            yy = -HS - 0.1 + (0.2 if row % 2 else 0.0)
            while yy < HS + 0.1:
                if rs.random() > 0.1 - row * 0.0 and not (row > 3 and rs.random() < 0.3):
                    out.append((block_p(rs), (-0.38 + J(0.025), yy + J(0.02), row * 0.19, 0, 0, J(0.06))))
                yy += 0.4
        # bariyer üstünde torbalar, filiz demiri, briket arkası destek
        for cy, w in spans(rs, -HS, HS, 0.55, 0.7):
            if rs.random() < 0.75:
                out.append((bag_p(rs), (0.08, cy, 0.8, J(0.05), J(0.05), 1.5708 + J(0.2))))
                if rs.random() < 0.4:
                    out.append((bag_p(rs), (0.08, cy + J(0.12), 0.96, J(0.05), J(0.05), 1.5708 + J(0.3))))
        for _ in range(rs.randint(1, 3)):
            out.append((rebar_p(rs), (-0.38, J(HS), rs.uniform(0.6, 1.0), J(0.3), J(0.3), 0)))
        for _ in range(rs.randint(0, 2)):
            out.append((tire_p(rs), (rs.uniform(0.55, 0.75), J(HS), 0, 0, 0, J(3))))
        if rs.random() < 0.5:
            out.append((fence_p(rs, rs.uniform(1.0, 1.6), rs.uniform(1.0, 1.4)), (-0.6, J(0.5), 0, J(0.05), rs.uniform(0.05, 0.2), J(0.1))))
    elif tier == "celik":
        # I-profil dikmeler (eşit aralıklı değil)
        y = -HS
        while y < HS + 0.05:
            out.append((ibeam_p(rs, rs.uniform(1.6, 2.0)), (-0.14, y, 0, J(0.03), J(0.04), J(0.1))))
            y += rs.uniform(0.6, 0.95)
        # yamalı levha duvar: farklı boy, farklı malzeme, üst üste binen, aralarda mazgal
        z = 0.0
        while z < 1.5:
            h = rs.uniform(0.5, 0.85)
            yy = -HS - 0.1
            while yy < HS - 0.1:
                w = min(rs.uniform(0.5, 1.2), HS + 0.2 - yy)
                if rs.random() < 0.3:
                    p = container_panel_p(rs, w, h)
                else:
                    p = plate_p(rs, w, h)
                if not (z > 0.7 and rs.random() < 0.18):
                    out.append((p, (0.0 + J(0.03), yy + w / 2, z, J(0.04), J(0.05), J(0.05))))
                yy += w - rs.uniform(0.02, 0.12)
            z += h - rs.uniform(0.03, 0.1)
        # yatay ray kuşaklar
        for zz in (0.55, 1.2):
            if rs.random() < 0.7:
                out.append((rail_p(rs, SEG * rs.uniform(0.6, 0.95)), (-0.1, J(0.15), zz, 0, 0, J(0.04))))
        # önde kirpi(ler), dipte torbalar, arkada beton
        for _ in range(rs.randint(1, 2)):
            out.append((hedgehog_p(rs), (rs.uniform(0.85, 1.05), J(HS - 0.3), 0, 0, 0, J(3))))
        for cy, w in spans(rs, -HS, HS, 0.55, 0.75):
            if rs.random() < 0.6:
                out.append((bag_p(rs), (0.26, cy, 0, 0, 0, 1.5708 + J(0.2))))
        if rs.random() < 0.6:
            out.append((jersey_p(rs, rs.uniform(1.1, 1.6)), (-0.55, J(0.4), 0, 0, 0, J(0.1))))
        if rs.random() < 0.5:
            out.append((wire_tangle_p(rs, rs.uniform(1.0, 2.0)), (0.0, J(0.4), rs.uniform(1.4, 1.6), 0, 0, J(0.1))))
    return out


# ------------------------------------------------------------------ hasar
def debris(coll, kind, x, y, rs, n=6):
    """Kırılan parçadan kalan enkaz: kıymık, sac parçası, kum yığını, beton topağı."""
    for i in range(n):
        px = max(-1.3, min(1.45, x + rs.uniform(-0.6, 0.9)))
        py = max(-HS - 0.2, min(HS + 0.2, y + rs.uniform(-0.6, 0.6)))
        if kind == "wood":
            o = cube("splinter", rs.uniform(0.04, 0.09), rs.uniform(0.15, 0.5), 0.02, MAT["wood_raw"] if "wood_raw" in MAT else MAT["wood2"],
                     rot=(0, 0, rs.uniform(0, 3.14)), color=wood_tint(rs), jag=0.01, rs=rs)
        elif kind == "sand":
            o = cube("sandpile", 1, 1, 1, MAT["sand"])
            md = o.modifiers.new("s", "SUBSURF"); md.levels = 2; md.render_levels = 2
            s = rs.uniform(0.25, 0.5)
            o.scale = (s, s * rs.uniform(0.7, 1.2), s * 0.22)
            for poly in o.data.polygons:
                poly.use_smooth = True
            o.location = (px, -py, -s * 0.05)
            coll.objects.link(o)
            if rs.random() < 0.5:   # yırtık torba
                rag = cube("torn", 0.4, 0.3, 0.02, MAT[rs.choice(("hessian", "poly"))], bevel=0.01, loc=(px + 0.1, -py, 0.03), rot=(0, 0, rs.uniform(0, 3)))
                coll.objects.link(rag)
            continue
        elif kind == "concrete":
            s = rs.uniform(0.08, 0.22)
            o = cube("chunk", s, s * rs.uniform(0.6, 1.3), s * 0.6, MAT["concrete"], bevel=0.01, jag=s * 0.4, rs=rs,
                     rot=(rs.uniform(0, 1), rs.uniform(0, 1), rs.uniform(0, 3)))
        elif kind == "metal":
            o = corr_sheet(rs.uniform(0.15, 0.4), rs.uniform(0.12, 0.3), MAT["corr"], rs, dents=1)
            o.rotation_euler = (0, 1.5708 + rs.uniform(-0.2, 0.2), rs.uniform(0, 3))
            o.location = (px, -py, 0.02)
            coll.objects.link(o)
            continue
        else:
            o = cube("bit", rs.uniform(0.05, 0.12), rs.uniform(0.05, 0.12), rs.uniform(0.03, 0.06), MAT["tire"])
        o.location = (px, -py, 0)
        coll.objects.link(o)


def damage_pose(piece, pose, rs, stage):
    """Hasar aşamasına göre parçayı yerinde bırak / eğ / devir / kır. ('keep'|'tilt'|'fall'|'break'|'crack', yeni poz)."""
    x, y, z, rx, ry, rz = pose
    hnorm = min(1.0, (z + piece.height * 0.5) / 1.6)
    r = rs.random() * 0.55 + (1.0 - hnorm) * 0.45     # yüksekteki parçalar önce düşer
    th_fall = [0.0, 0.33, 0.62, 0.95][stage]
    th_break = [0.0, 0.05, 0.3, 0.7][stage]
    th_tilt = [0.0, 0.6, 0.8, 1.0][stage]
    if piece.fall == "none":
        if stage >= 2 and rs.random() < 0.5:
            return "fall", (x + rs.uniform(-0.3, 0.3), y, 0, rs.uniform(-0.3, 0.3), rs.uniform(-1.2, 1.2), rz)
        return "keep", pose
    if r < th_break:
        return "break", pose
    if r < th_fall:
        d = 1 if rs.random() < 0.6 else -1
        if piece.fall == "slide":
            nz = max(0.0, z - 0.17 * rs.randint(1, 3)) if z > 0.05 else 0.0
            return "fall", (max(-1.25, min(1.4, x + d * rs.uniform(0.2, 0.7))), y + rs.uniform(-0.3, 0.3), nz * 0.3, rs.uniform(-0.2, 0.2), rs.uniform(-0.25, 0.25), rz + rs.uniform(-0.8, 0.8))
        if piece.fall == "flat":
            return "fall", (x + d * rs.uniform(0.2, 0.6), y + rs.uniform(-0.3, 0.3), 0.0, 0, 0, rs.uniform(0, 3))
        if piece.fall == "crack":
            return "crack", (x, y, 0, rs.uniform(-0.05, 0.05), d * rs.uniform(0.15, 0.35), rz + rs.uniform(-0.2, 0.2))
        # devrilen parça kök noktasından d yönüne boyu kadar uzanır: ucu kare içinde kalsın
        h = piece.height
        rx_ = x + d * rs.uniform(0.0, 0.25)
        lim = 1.5 if d > 0 else -1.35
        end = rx_ + d * h * 0.95
        if (d > 0 and end > lim) or (d < 0 and end < lim):
            rx_ -= end - lim
        dz = rs.uniform(-0.35, 0.35) * (1.0 if h < 1.0 else 0.6)
        ny = max(-HS + 0.1, min(HS - 0.1, y + rs.uniform(-0.3, 0.3)))
        return "fall", (rx_, ny, piece.lie, rs.uniform(-0.15, 0.15), d * (1.5708 - rs.uniform(0.0, 0.25)), rz + dz)
    if r < th_tilt:
        return "tilt", (x + rs.uniform(-0.05, 0.08), y + rs.uniform(-0.05, 0.05), z * (0.97 if stage else 1), rx + rs.uniform(-0.12, 0.12), ry + rs.uniform(-0.18, 0.12), rz + rs.uniform(-0.15, 0.15))
    return "keep", pose


def build_combo(tier, stage, variant):
    coll = bpy.data.collections.new("%s_%d_%d" % (tier, stage, variant))
    sc.collection.children.link(coll)
    rs = random.Random(1000 + TIERS.index(tier) * 100 + variant)
    items = build_tier(tier, rs)
    build_berm(coll, random.Random(3000 + TIERS.index(tier) * 100 + variant), stage)
    rd = random.Random(5000 + TIERS.index(tier) * 100 + variant * 10 + stage)
    for piece, pose in items:
        act, np_ = damage_pose(piece, pose, rd, stage)
        if act == "break":
            debris(coll, piece.kind, pose[0], pose[1], rd, n=rd.randint(3, 7))
            continue
        if act == "crack":
            for s, dy in ((-1, -0.45), (1, 0.45)):
                root = place(coll, piece, (np_[0] + rd.uniform(-0.05, 0.1), pose[1] + dy * 0.1, 0, np_[3], np_[4] * s, np_[5] + s * 0.15))
                root.scale = (1, 0.48, 1)
                root.location.y = -(pose[1] + dy)
            debris(coll, "concrete", pose[0], pose[1], rd, n=8)
            continue
        place(coll, piece, np_)
        if act == "fall" and stage >= 2 and rd.random() < 0.4:
            debris(coll, piece.kind, np_[0], np_[1], rd, n=2)
    if stage >= 2:
        # yanık / is lekesi: koyu yassı lekeler
        for i in range(stage - 1):
            o = cube("scorch", 1, 1, 0.01, MAT["tire"])
            md = o.modifiers.new("s", "SUBSURF"); md.levels = 2; md.render_levels = 2
            s = rd.uniform(0.4, 0.7)
            o.scale = (s, s * 1.3, 1)
            o.location = (rd.uniform(0.2, 0.8), -rd.uniform(-0.8, 0.8), 0.01)
            coll.objects.link(o)
    return coll


def build_wire(stage, variant):
    """Concertina dikenli tel: helis bobin + kazıklar. Hasarda bobin ezilir, kopar, kazıklar devrilir."""
    coll = bpy.data.collections.new("wire_%d_%d" % (stage, variant))
    sc.collection.children.link(coll)
    rd = random.Random(9000 + stage * 10 + variant)
    R = 0.42 * rd.uniform(0.9, 1.05)
    turns = 9
    cut = [None, None, (0.55, 0.62), (0.2, 0.75)][stage]
    if cut and variant:
        cut = (cut[0] - 0.1 * variant, cut[1] - 0.1 * variant)
    sag = [0.0, 0.12, 0.3, 0.55][stage]
    n = turns * 24
    segs, cur = [], []
    ph = rd.uniform(0, 6)
    for i in range(n + 1):
        t = i / n
        if cut and cut[0] < t < cut[1]:
            if cur:
                segs.append(cur); cur = []
            continue
        a = 2 * math.pi * turns * t + ph
        yy = -SEG / 2 + SEG * t
        squash = 1.0 - sag * (0.6 + 0.4 * math.sin(t * 7 + variant * 2))
        x = R * math.cos(a) + rd.uniform(-0.02, 0.02) + 0.06 * math.sin(t * 5 + variant)
        z = R + R * math.sin(a) * squash - (R * sag * 0.8) + 0.04 * math.sin(t * 9 + ph)
        cur.append((x, yy + 0.04 * math.sin(a), max(0.02, z)))
    if cur:
        segs.append(cur)
    for sp in segs:
        o = curve_obj("wire", [(x, -y, z) for x, y, z in sp], 0.004, MAT["wire"])
        coll.objects.link(o)
        for k in range(0, len(sp), 3):
            x, y, z = sp[k]
            b = cube("barb", 0.035, 0.008, 0.008, MAT["wire"], loc=(x, -y, z), rot=(rd.uniform(0, 3), rd.uniform(0, 3), rd.uniform(0, 3)))
            coll.objects.link(b)
    # takılı kalmış paçavralar, teneke (alarm) ve kazıklar
    for _ in range(rd.randint(1, 3)):
        t = rd.uniform(0.1, 0.9)
        rg = cube("rag", rd.uniform(0.1, 0.25), rd.uniform(0.1, 0.2), 0.01, MAT["rag"], loc=(rd.uniform(-0.3, 0.3), -(-SEG / 2 + SEG * t), rd.uniform(0.3, 0.7)),
                  rot=(rd.uniform(0.5, 1.5), 0, rd.uniform(0, 3)), color=rd.choice([(0.3, 0.25, 0.2), (0.4, 0.1, 0.08), (0.5, 0.48, 0.42)]))
        coll.objects.link(rg)
    for yy in (-0.9 + rd.uniform(-0.1, 0.1), rd.uniform(-0.1, 0.1), 0.9 + rd.uniform(-0.1, 0.1)):
        if rd.random() < 0.5:
            p = Piece([cyl("picket", 0.025, 1.0, MAT["rust"], seg=8)], 1.0, 0.03, "metal")
        else:
            p = post_p(rd, 1.0, 0.03)
        if stage >= 2 and rd.random() < 0.5:
            place(coll, p, (rd.uniform(-0.3, 0.3), yy, 0.03, 0, rd.choice((-1, 1)) * 1.4, rd.uniform(-0.5, 0.5)))
        else:
            place(coll, p, (0.0, yy, 0, rd.uniform(-0.08, 0.08), rd.uniform(-0.1, 0.1) * (1 + stage), 0))
    return coll


# ------------------------------------------------------------------ render: her bileşimi kur, çiz, sil (sahne hafif kalır)
setup_day_light()
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
pivot = bpy.data.objects.new("root", None); sc.collection.objects.link(pivot)
pivot.rotation_euler = (0, 0, -ROT)
pts = [project(xx * PX, yy * PX, zz * PX) for xx in (-1.6, 1.8) for yy in (-SEG / 2 - 0.45, SEG / 2 + 0.45) for zz in (0, 2.2)]
sx0 = math.floor(min(p[0] for p in pts)); sx1 = math.ceil(max(p[0] for p in pts))
sy0 = math.floor(min(p[1] for p in pts)); sy1 = math.ceil(max(p[1] for p in pts))
W, H = sx1 - sx0, sy1 - sy0
setup_camera(sx0, sy0, W, H, args.scale)
fw, fh = sc.render.resolution_x, sc.render.resolution_y
names = ["%s_%d_%d" % (t, st, v) for t in TIERS for st in range(STAGES) for v in range(VARIANTS)]
names += ["wire_%d_%d" % (st, v) for st in range(STAGES) for v in range(WIRE_VARIANTS)]
only = args.only.split(",") if args.only else None
frames = {}
for name in names:
    if only and not any(name.startswith(o) for o in only):
        continue
    parts = name.split("_")
    coll = build_wire(int(parts[1]), int(parts[2])) if parts[0] == "wire" else build_combo(parts[0], int(parts[1]), int(parts[2]))
    for ob in coll.objects:
        if ob.parent is None:
            ob.parent = pivot
    bpy.context.view_layer.update()
    render(os.path.join(args.out, "_tmp_" + name + ".png"), args.samples)
    frames[name] = "_tmp_" + name + ".png"
    for ob in list(coll.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.collections.remove(coll)
    for me in [m for m in bpy.data.meshes if m.users == 0]:
        bpy.data.meshes.remove(me)
    for cu in [c for c in bpy.data.curves if c.users == 0]:
        bpy.data.curves.remove(cu)
# atlas
names = list(frames.keys())
cols = 8
rows = (len(names) + cols - 1) // cols
atlas = np.zeros((rows * fh, cols * fw, 4), np.float32)
meta = {"seg_m": SEG, "seg_px": SEG * PX, "frame": [fw, fh], "scale": args.scale,
        "anchor": [-sx0 * args.scale, -sy0 * args.scale], "tiers": TIERS, "stages": STAGES, "variants": VARIANTS,
        "wire_variants": WIRE_VARIANTS, "frames": {}}
for i, name in enumerate(names):
    img = bpy.data.images.load(os.path.join(args.out, frames[name]))
    px = np.empty(fw * fh * 4, np.float32); img.pixels.foreach_get(px)
    arr = px.reshape(fh, fw, 4)[::-1]
    r_, c_ = divmod(i, cols)
    atlas[r_ * fh:(r_ + 1) * fh, c_ * fw:(c_ + 1) * fw] = arr
    meta["frames"][name] = [c_ * fw, r_ * fh, fw, fh]
    os.remove(os.path.join(args.out, frames[name]))
out = bpy.data.images.new("atlas", cols * fw, rows * fh, alpha=True)
out.pixels.foreach_set(atlas[::-1].ravel())
out.filepath_raw = os.path.join(args.out, "barricade.png"); out.file_format = "PNG"; out.save()
json.dump(meta, open(os.path.join(args.out, "barricade.json"), "w"), indent=1)
print("DONE", len(names), "frames", fw, "x", fh, flush=True)
