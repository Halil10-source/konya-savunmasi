"""Son Tren: Haydarpaşa — siper parçaları: 5 kademe x 4 hasar aşaması x 6 çeşit, ayrıca dikenli tel hattı.

Kıyamet sonrası, elde ne varsa üst üste yığılarak kurulmuş siperler. Bakış hattın ucundan ve yukarıdan olduğu için
yüzeyler düşmana eğimli (levha, kalas, kapı) ya da basamaklı (torba) kurulur: her malzeme oyunda okunur.
Kademe 0 hurda yığını (lastik, varil, koltuk, kasa, çöp torbası, eğik sac ve kapılar),
1 tahta perde (travers duvar, eğik kalaslar, sivri kazıklar), 2 kum torbası (basamaklı torba set, ahşap istinat),
3 beton (kırık yol bariyerleri, döşeme parçaları, filiz demirleri, torbalar),
4 çelik (perçinli eğik zırh levhaları, I-profil payandalar, tanksavar kirpisi).
Hasar 0 sağlam, 1 hasarlı, 2 ağır hasarlı, 3 yıkık (yerde enkaz).
Işık ön sahnenin (build_front.py) gündüz ve gece ışığıyla aynıdır; her kare iki kez çizilir.
Çıktı: --out klasörüne kare başına NAME_d.png / NAME_n.png ve barricade.json; tools/pack_barricade.py atlasları kurar.

Kullanım: python build_barricade.py --out KLASÖR [--scale 2.0] [--samples 24] [--only hurda_0] [--modes d,n]
"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("SONTREN_ROT", "-40")   # ön sahne: daha yatay bakış (üs -30 kalır)
from common import *
from common import _tex_layer, _grime
import parts
from parts import m as GPX
import street
from ruinkit import fbm, broken_slab, tube, raw_mesh

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--scale", type=float, default=2.0)
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--modes", default="d,n")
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


# ------------------------------------------------------------------ zemin seti ve döküntü
def berm_h(x, y, ph):
    """Siper dibindeki toprak/moloz setinin yüksekliği (m). Uçlarda incelir: komşu segmentle karışır."""
    prof = max(0.0, 1.0 - ((x - 0.05) / 0.85) ** 2) ** 1.2
    ay = abs(y)
    taper = 1.0 if ay < HS - 0.1 else max(0.0, 1.0 - (ay - (HS - 0.1)) / 0.45)
    taper = taper * taper * (3 - 2 * taper)
    wob = 1 + 0.25 * math.sin(y * 3.1 + ph[0]) + 0.15 * math.sin(y * 7.3 + ph[1]) + 0.12 * math.sin(x * 6 + y * 4 + ph[2])
    return 0.3 * prof * taper * wob


def litter(coll, rs, n, x0, x1, hfn, big=1.0):
    """Moloz ve çöp: beton topağı, tuğla, taş, kıymık, sac, teneke, şişe, kağıt, boş kovan."""
    for i in range(n):
        x = max(-0.95, min(1.25, rs.gauss((x0 + x1) / 2, (x1 - x0) / 3.2)))
        y = rs.uniform(-HS - 0.15, HS + 0.15)
        z = hfn(x, y)
        kind = rs.choices(("chunk", "stone", "brick", "splinter", "shred", "can", "paper", "casing", "rag"), (6, 9, 3, 3, 1.2, 1.2, 1, 4, 0.7))[0]
        rz = rs.uniform(0, 6.28)
        rot = (rs.uniform(-0.5, 0.5), rs.uniform(-0.5, 0.5), rz)
        if kind == "chunk":
            s = rs.uniform(0.04, 0.12) * big
            ob = hull_mesh(rs, s, MAT[rs.choice(("s_conc", "concrete", "concrete2"))]); z += s * 0.3
        elif kind == "stone":
            s = rs.uniform(0.015, 0.045)
            ob = hull_mesh(rs, s, MAT[rs.choice(("block", "concrete"))]); z += s * 0.3
        elif kind == "brick":
            ob = cube("brick", rs.uniform(0.1, 0.21), 0.1, 0.055, MAT["brick"], bevel=0.007, jag=0.03, rs=rs)
        elif kind == "splinter":
            ob = cube("splinter", rs.uniform(0.02, 0.06), rs.uniform(0.15, 0.5), 0.018, MAT[rs.choice(WOODS)], color=wood_tint(rs))
            rot = (rs.uniform(-0.15, 0.15), rs.uniform(-0.2, 0.2), rz)
        elif kind == "shred":
            ob = shreds(rs, rs.uniform(0.12, 0.3), rs.uniform(0.1, 0.22), MAT[rs.choice(("s_rust2", "s_tin", "paint_old"))], rs.choice(PAINT_COLS))
        elif kind == "can":
            ob = cyl("can", 0.033, 0.12, MAT["paint"], seg=12, color=rs.choice(PAINT_COLS)); rot = (1.5708, 0, rz); z += 0.03
        elif kind == "paper":
            ob = shreds(rs, 0.15, 0.21, MAT["paper"]); rot = (0, 0, rz); z += 0.004
        elif kind == "casing":
            ob = cyl("casing", 0.007, 0.05, MAT["brass"], seg=6); rot = (1.5708, 0, rz); z += 0.007
        else:
            ob = shreds(rs, rs.uniform(0.2, 0.4), rs.uniform(0.15, 0.3), MAT["s_cloth"]); rot = (0, 0, rz)
        ob.rotation_euler = rot
        ob.location = (x, -y, z - 0.004)
        coll.objects.link(ob)


def build_berm(coll, rs, stage):
    ph = [rs.uniform(0, 6.28) for _ in range(3)]
    x0, x1 = -0.85, 1.0
    y0, y1 = -HS - 0.4, HS + 0.4
    NU, NV = 60, 100
    U, V = np.meshgrid(np.linspace(0, 1, NU + 1), np.linspace(0, 1, NV + 1), indexing="ij")
    X, Y = x0 + (x1 - x0) * U, y0 + (y1 - y0) * V
    Z = np.vectorize(lambda a, b_: berm_h(a, b_, ph))(X, Y)
    Z = Z * (0.8 + 0.6 * (fbm(X + ph[0], Y + ph[1], 2.2, 5, 11) - 0.5)) + (fbm(X, Y, 7.0, 3, 5) - 0.5) * 0.05 * np.clip(Z * 8, 0, 1) - 0.012
    id_ = np.arange(X.size).reshape(X.shape)
    o = raw_mesh("berm", np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4), MAT["berm"], coll, True)
    fa = o.data.attributes.new("fade", "FLOAT", "POINT")
    fa.data.foreach_set("value", np.clip(np.minimum(np.minimum(U, 1 - U) / 0.3, np.minimum(V, 1 - V) / 0.16), 0, 1).reshape(-1).astype(np.float32))
    litter(coll, rs, 90 + stage * 45, -0.75, 1.0, lambda x, y: berm_h(x, y, ph) * 0.85, 1.0 + 0.25 * stage)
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
    (parçalar uçlardan biraz taşabilir: komşu segmentlerle iç içe geçsin). ry < 0: tepesi geriye (bize) yatık."""
    out = []
    J = lambda a: rs.uniform(-a, a)
    add = lambda p, *pose: out.append((p, tuple(pose)))

    def glacis(x, y0, y1, lean, kinds, wts, hh=(1.0, 1.35)):
        """Düşmana eğimli kaplama: eğik sac, kapı, kalas, palet, levha; yüzeyi yukarıdan görünür."""
        for cy, w in spans(rs, y0, y1, 0.5, 0.95):
            k = rs.choices(kinds, wts)[0]
            ln = lean + J(0.09)
            h = rs.uniform(*hh)
            if k == "tin":
                add(sheet_p(rs, w + 0.1, h, rs.choice(("s_tin", "corr", "corr2"))), x + J(0.05), cy, 0.02, J(0.06), ln, J(0.12))
            elif k == "door":
                d = door_p(rs); add(d, x + 0.12 + J(0.05), cy, 0.0, J(0.05), ln - 0.12, J(0.12))
            elif k == "cardoor":
                add(cardoor_p(rs), x + J(0.05), cy, 0.05, J(0.08), ln, J(0.2))
            elif k == "planks":
                y = cy - w / 2
                while y < cy + w / 2:
                    pw = rs.uniform(0.13, 0.23)
                    add(plank_p(rs, h * rs.uniform(0.9, 1.25), pw, 0.035), x + J(0.05), y + pw / 2, 0.0, J(0.05), ln + J(0.04), J(0.08))
                    y += pw + rs.uniform(0.0, 0.035)
            elif k == "pallet":
                add(pallet_p(rs), x, cy, 0.03, J(0.05), ln, J(0.15))
            elif k == "plate":
                add(plate_p(rs, w + 0.04, h, slit=rs.random() < 0.35), x + J(0.03), cy, 0.0, J(0.025), ln, J(0.04))
            elif k == "container":
                add(container_panel_p(rs, w + 0.05, h), x + J(0.04), cy, 0.0, J(0.03), ln, J(0.05))

    def bagrow(x, z, along, y0=-HS - 0.05, y1=HS + 0.05, skip=0.0, off=0.0):
        st = 0.56 if along else 0.345
        y = y0 + off
        while y < y1:
            if rs.random() >= skip:
                add(bag_p(rs), x + J(0.03), y + st / 2 + J(0.02), z, J(0.05), J(0.05), (1.5708 if along else 0.0) + J(0.12))
            y += st

    if tier == "hurda":
        sofa = rs.random() < 0.4
        y = -HS
        while y < HS - 0.1:
            k = "sofa" if sofa and y < -0.1 else rs.choices(("tires", "drums", "crates", "bin", "junk", "bags"), (3.4, 2.6, 1.6, 1.0, 1.4, 1.2))[0]
            if k == "sofa":
                sofa = False
                add(mdl("sofa_02", rs, rot=-1.5708 + J(0.12), height=0.7, lie=0.3, kind="wood"), -0.12, y + 0.92, 0.0, 0, 0, 0)
                add(mdl("trashbag", rs, rot=J(3), kind="rubber"), -0.05, y + 0.5 + J(0.2), 0.5, 0, 0, 0)
                y += 1.85
            elif k == "tires":
                for xx, n in ((-0.34, rs.randint(3, 5)), (0.28, rs.randint(2, 4))):
                    a, b_ = J(0.05), J(0.05)
                    for j in range(n):
                        t = mdl("old_tyre", rs, rot=0, tilt=(1.5708, 0), dz=0.09, height=0.18, lie=0.09, kind="rubber")
                        add(t, xx + a + J(0.035), y + 0.32 + b_ + J(0.035), j * 0.165, J(0.05), J(0.05), J(3))
                y += rs.uniform(0.58, 0.68)
            elif k == "drums":
                nm = lambda: rs.choice(("Barrel_01", "Barrel_02", "barrel_03"))
                for xx in (-0.33, 0.27):
                    add(mdl(nm(), rs, rot=J(3), height=0.88, lie=0.28, fall="tip"), xx + J(0.05), y + 0.3 + J(0.05), 0, J(0.04), J(0.05), 0)
                if rs.random() < 0.55:
                    add(mdl("old_tyre", rs, tilt=(1.5708, 0), dz=0.09, height=0.18, kind="rubber"), J(0.3), y + 0.3, 0.88, J(0.08), J(0.12), J(3))
                y += rs.uniform(0.58, 0.68)
            elif k == "crates":
                add(mdl("wooden_crate_02", rs, rot=J(0.15), height=0.47, lie=0.24, kind="wood"), -0.05, y + 0.3, 0, 0, 0, 0)
                add(mdl(rs.choice(("wooden_crate_01", "old_military_crate")), rs, rot=1.5708 + J(0.3), height=0.35, kind="wood"), -0.2 + J(0.08), y + 0.35, 0.47, 0, 0, 0)
                if rs.random() < 0.6:
                    add(mdl(rs.choice(("plastic_crate_01", "plastic_crate_02")), rs, rot=J(3), height=0.26), 0.25, y + 0.3, 0.47, J(0.1), J(0.1), 0)
                y += rs.uniform(0.62, 0.72)
            elif k == "bin":
                add(mdl("exterior_aircon_unit", rs, rot=1.5708 + J(0.25), part="aircon_unit$", height=0.9, lie=0.2), 0.05, y + 0.42, 0, J(0.05), J(0.1), 0)
                add(mdl("trashbag", rs, rot=J(3), kind="rubber"), -0.45, y + 0.3, 0, 0, 0, 0)
                add(mdl("trashbag", rs, rot=J(3), kind="rubber", scale=0.9), -0.42, y + 0.62, 0.15, 0, 0, 0)
                y += 0.8
            elif k == "junk":
                add(fridge_p(rs), 0.45, y + 0.36, 0.29, 0, -1.5708, J(0.12))        # sırtüstü buzdolabı
                add(mdl("Television_01", rs, rot=J(3), height=0.46), -0.15 + J(0.2), y + 0.36, 0.58, J(0.1), J(0.1), 0)
                add(mdl(rs.choice(("rusted_wheel_rim_01", "rusted_wheel_rim_02")), rs, tilt=(1.5708, 0), dz=0.08, height=0.15), 0.15, y + 0.25, 0.58, 0, 0.1, 0)
                y += 0.75
            else:
                for xx in (-0.35, 0.22):
                    for j in range(rs.randint(2, 4)):
                        add(bag_p(rs), xx + J(0.05), y + 0.26 + J(0.04), j * 0.15, J(0.04), J(0.04), J(0.3))
                y += 0.55
        glacis(0.98, -HS - 0.05, HS + 0.05, -0.72, ("tin", "door", "cardoor", "planks", "pallet", "gap"), (3, 1.3, 1.6, 2.2, 1.2, 1.2), (0.85, 1.2))
        for _ in range(rs.randint(1, 3)):
            add(mdl(rs.choice(("trashbag", "plastic_crate_02", "metal_jerrycan", "metal_jerrycan_green", "plastic_container")), rs, rot=J(3), height=0.4, kind="rubber"), rs.uniform(-0.85, -0.65), J(HS), 0, 0, 0, 0)
        if rs.random() < 0.6:
            add(wire_tangle_p(rs, rs.uniform(1.0, 1.9)), 0.1, J(0.3), rs.uniform(0.8, 0.95), J(0.1), J(0.1), J(0.1))
        if rs.random() < 0.35:
            add(sign_p(rs), 0.55, J(0.8), 0, J(0.15), rs.uniform(-0.35, 0.1), J(0.6))
    elif tier == "tahta":
        # üst üste travers/kalın kereste duvar: basamaklı, uçları kaçık
        for row in range(6):
            yy = -HS - 0.2 - rs.uniform(0, 0.4)
            while yy < HS:
                L = rs.uniform(1.0, 2.0)
                th = 0.17
                o = cube("sleeper", 0.24, L, th, MAT[rs.choice(("s_timber", "wood2", "wood3"))], bevel=0.018, color=wood_tint(rs))
                add(Piece([o], th, 0.09, "wood", fall="slide"), -0.02 - row * 0.02 + J(0.03), yy + L / 2, row * th, 0, 0, J(0.025))
                yy += L + rs.uniform(0.01, 0.06)
        y = -HS + 0.1
        while y < HS + 0.05:       # dikmeler (iki yanda)
            add(post_p(rs, rs.uniform(1.15, 1.6), rs.uniform(0.06, 0.08)), -0.28, y + J(0.06), 0, J(0.04), J(0.05), J(0.2))
            y += rs.uniform(0.7, 0.95)
        glacis(0.95, -HS - 0.05, HS + 0.05, -0.74, ("planks", "pallet", "door", "tin", "gap"), (5, 1.6, 1.0, 1.0, 0.9), (1.0, 1.4))
        for cy, w in spans(rs, -HS, HS, 0.34, 0.5):      # sivri kazıklar düşmana uzanır
            if rs.random() < 0.8:
                add(stake_p(rs, rs.uniform(1.0, 1.35)), 0.42, cy + J(0.05), 0.12, J(0.12), rs.uniform(0.72, 0.95), J(0.15))
        bagrow(1.02, 0.0, True, skip=0.3)
        for cy, w in spans(rs, -HS, HS, 0.6, 1.0):       # arkada payanda ve malzeme
            if rs.random() < 0.6:
                add(plank_p(rs, rs.uniform(1.0, 1.25), 0.14, 0.06), -0.82, cy, 0, J(0.05), rs.uniform(0.5, 0.62), J(0.1))
            elif rs.random() < 0.7:
                add(mdl(rs.choice(("wooden_crate_01", "wooden_military_crate", "Barrel_02", "wooden_bucket_01", "metal_toolbox")), rs, rot=1.5708 + J(0.4), height=0.4, kind="wood"), -0.72, cy, 0, 0, 0, 0)
        if rs.random() < 0.5:
            add(wire_tangle_p(rs, rs.uniform(1.2, 2.0)), 0.0, J(0.2), 0.98, 0, 0, J(0.1))
    elif tier == "kum":
        # basamaklı torba set: altta üç, üstte tek sıra; kafa ve boy örgüsü dönüşümlü
        z = 0.0; dz = 0.152
        bagrow(-0.32, z, False); bagrow(0.27, z, False); bagrow(0.78, z, True, off=-0.2)
        z += dz; bagrow(-0.3, z, False, off=0.16); bagrow(0.25, z, False, off=-0.16); bagrow(0.7, z, True, off=0.1, skip=0.08)
        z += dz; bagrow(-0.4, z, True, off=-0.1); bagrow(-0.02, z, False); bagrow(0.48, z, True, off=-0.25, skip=0.05)
        z += dz; bagrow(-0.28, z, False, off=0.17); bagrow(0.26, z, False, off=-0.1, skip=0.04)
        z += dz; bagrow(-0.24, z, False); bagrow(0.2, z, True, off=0.15, skip=0.05)
        z += dz; bagrow(-0.06, z, False, off=0.16, skip=0.04)
        z += dz
        c = rs.uniform(-0.7, 0.7)       # mazgal: iki yanı yüksek
        for y0, y1 in ((-HS, c - 0.3), (c + 0.3, HS)):
            if y1 - y0 > 0.4:
                bagrow(-0.04, z, False, y0, y1, 0.08)
                if y1 - y0 > 0.9 and rs.random() < 0.8:
                    m_ = rs.uniform(y0 + 0.3, y1 - 0.3)
                    bagrow(-0.04, z + dz, True, m_ - 0.3, m_ + 0.3)
        for cy, w in spans(rs, -HS, HS, 0.75, 1.1):      # arkada ahşap istinat
            add(post_p(rs, rs.uniform(0.95, 1.25), 0.05), -0.7, cy - w / 2, 0, J(0.05), J(0.06), 0)
            for j in range(3):
                if rs.random() < 0.85:
                    add(hplank_p(rs, w + 0.1, 0.2), -0.65, cy, 0.24 + j * 0.24, J(0.03), 0, 0)
        for _ in range(rs.randint(1, 2)):
            add(mdl(rs.choice(("ammo_box", "wooden_military_crate", "metal_jerrycan_green", "old_military_crate")), rs, rot=1.5708 + J(0.5), height=0.35, kind="wood"), rs.uniform(-0.98, -0.88), J(HS - 0.2), 0, 0, 0, 0)
        if rs.random() < 0.5:
            add(mdl("rusted_spade_01", rs, height=1.1, lie=0.05, fall="tip"), -0.52, J(0.8), 0.1, 0, rs.uniform(0.12, 0.3), J(1.5))
        for _ in range(rs.randint(1, 2)):
            add(bag_p(rs, flat=0.5), rs.uniform(1.0, 1.15), J(HS), 0, J(0.1), J(0.1), J(3))
    elif tier == "beton":
        y = -HS - 0.05
        first = True
        while y < HS - 0.35:       # taranmış yol bariyerleri: dizi hafif kırık
            nm = "concrete_road_barrier" if rs.random() < 0.7 else "concrete_road_barrier_02"
            L = 1.56
            k = min(1.0, max(0.62, (HS + 0.1 - y) / L))
            p = mdl(nm, rs, rot=1.5708 + (math.pi if rs.random() < 0.5 else 0), height=0.83, lie=0.32, kind="concrete", fall="none2")
            p.objs[0].scale = (k, 1.0, 1.0)
            add(p, 0.22 + J(0.05), y + L * k / 2, 0, J(0.02), J(0.04), J(0.07))
            y += L * k + rs.uniform(0.02, 0.1)
        for cy, w in spans(rs, -HS, HS, 0.6, 0.95):       # önde kırık döşeme parçaları (eğik), demirleri sarkık
            if rs.random() < 0.75:
                o = broken_slab("slab", (0, 0, 0), w + 0.15, rs.uniform(0.75, 1.0), 0.13, (0, 0, 0), MAT["s_conc"], rs.randint(1, 9999), MAT["s_rust2"], 0.16, props_coll, 5)
                if o is not None:
                    kids = [q for q in bpy.data.objects if q.parent is o]
                    M_ = Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Z")   # levhayı dikey düzleme al
                    for q in [o] + kids:
                        q.parent = None; q.matrix_world = Matrix.Translation((0, 0, 0.42)) @ M_ @ q.matrix_basis
                        props_coll.objects.unlink(q)
                    add(Piece([o] + kids, 0.85, 0.07, "concrete"), 0.98 + J(0.05), cy, 0.0, J(0.06), -0.8 + J(0.1), J(0.12))
        # arkada briket + çimento torbası dizisi
        for row in range(rs.randint(3, 4)):
            yy = -HS - 0.05 + (0.2 if row % 2 else 0.0)
            while yy < HS + 0.05:
                if rs.random() > 0.06 + row * 0.05:
                    add(block_p(rs), -0.42 + J(0.02), yy + J(0.015), row * 0.19, 0, 0, J(0.06))
                yy += 0.4
        c = rs.uniform(-0.6, 0.6)      # bariyerin üstünde yer yer torba öbekleri; beton görünür kalır
        bagrow(0.2, 0.82, False, c - 0.5, c + 0.5)
        bagrow(0.18, 0.97, True, c - 0.3, c + 0.3)
        bagrow(-0.42, 0.19 * 3.6, True, skip=0.35)
        for _ in range(rs.randint(1, 3)):
            add(rebar_p(rs), 0.2 + J(0.1), J(HS), 0.7, J(0.3), J(0.3), 0)
        if rs.random() < 0.6:
            add(mdl("old_tyre", rs, tilt=(1.5708, 0), dz=0.09, height=0.18, kind="rubber"), 1.2, J(HS), 0, 0, 0, J(3))
    elif tier == "celik":
        y = -HS + 0.1
        while y < HS + 0.05:       # arkada I-profil dikme + payanda
            add(ibeam_p(rs, rs.uniform(1.25, 1.55)), -0.12, y, 0, J(0.02), J(0.03), J(0.05))
            add(ibeam_p(rs, 1.25), -0.95, y + 0.08, 0, 0, 0.72, 0)
            y += rs.uniform(0.75, 1.0)
        glacis(0.86, -HS - 0.05, HS + 0.05, -0.66, ("plate", "container"), (6, 1.2), (1.18, 1.32))
        for cy, w in spans(rs, -HS - 0.05, HS + 0.05, 0.6, 1.0):       # üst yaka: dikçe zırh, aralarında mazgal
            if rs.random() < 0.78:
                add(plate_p(rs, w - 0.06, rs.uniform(0.42, 0.55)), 0.06 + J(0.02), cy, 0.88, J(0.03), -0.28 + J(0.05), J(0.05))
        bagrow(-0.2, 0.86, False, skip=0.18)
        bagrow(-0.42, 0.0, True); bagrow(-0.42, 0.15, True, off=0.2, skip=0.2)
        for _ in range(rs.randint(1, 2)):
            add(hedgehog_p(rs), rs.uniform(1.05, 1.2), J(HS - 0.3), 0, 0, 0, J(3))
        bagrow(1.0, 0.0, True, skip=0.35)
        if rs.random() < 0.6:
            add(rail_p(rs, SEG * rs.uniform(0.6, 0.9)), 0.42, J(0.15), 0.56, 0, -0.66, J(0.03))
        if rs.random() < 0.5:
            add(mdl(rs.choice(("ammo_box", "wooden_military_crate", "propane_tank", "portable_welding_cart")), rs, rot=J(3), height=0.4), -0.75, J(HS - 0.3), 0, 0, 0, 0)
        if rs.random() < 0.6:
            add(wire_tangle_p(rs, rs.uniform(1.2, 2.0)), 0.02, J(0.3), 1.32, 0, 0, J(0.05))
    return out


# ------------------------------------------------------------------ hasar
def debris(coll, kind, x, y, rs, n=6):
    """Kırılan parçadan kalan enkaz: kıymık, bükük sac, dökülmüş kum ve boş torba, beton topağı, lastik parçası."""
    for i in range(n):
        px = max(-1.1, min(1.4, x + rs.uniform(-0.6, 0.8)))
        py = max(-HS - 0.15, min(HS + 0.15, y + rs.uniform(-0.55, 0.55)))
        rz = rs.uniform(0, 6.28)
        z = 0.03 + 0.12 * max(0.0, 1 - ((px - 0.1) / 0.8) ** 2)
        if kind == "wood":
            o = cube("splinter", rs.uniform(0.04, 0.16), rs.uniform(0.25, 0.8), 0.03, MAT[rs.choice(WOODS)], rot=(rs.uniform(-0.25, 0.25), rs.uniform(-0.3, 0.3), rz), color=wood_tint(rs), jag=0.012, rs=rs)
        elif kind == "sand":
            if rs.random() < 0.45:
                s = rs.uniform(0.2, 0.42)
                U, T = np.meshgrid(np.linspace(0, 1, 12), np.linspace(0, 2 * np.pi, 25), indexing="ij")
                R_ = U * s * (1 + 0.25 * np.sin(T * 3 + rz))
                Zs = s * 0.3 * (1 - U ** 1.3) + (fbm(U * 3 + px, T, 2.0, 3, 9) - 0.5) * 0.03 - 0.02
                id_ = np.arange(U.size).reshape(U.shape)
                o = raw_mesh("sandpile", np.stack([R_ * np.cos(T), R_ * np.sin(T), Zs], -1).reshape(-1, 3), np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4), MAT["sand"], coll, True)
                o.location = (px, -py, z - 0.03)
                continue
            o = bpy.data.objects.new("empty_bag", bag_mesh(rs))      # boşalmış torba
            o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = rs.choice(BAGS)
            o.scale = (rs.uniform(0.8, 1.05), rs.uniform(0.95, 1.2), rs.uniform(0.25, 0.7)); o.rotation_euler = (rs.uniform(-0.2, 0.2), rs.uniform(-0.2, 0.2), rz)
        elif kind == "concrete":
            s = rs.uniform(0.07, 0.24)
            o = hull_mesh(rs, s, MAT[rs.choice(("s_conc", "concrete", "concrete2"))]); o.rotation_euler = (rs.uniform(-0.6, 0.6), rs.uniform(-0.6, 0.6), rz); z += s * 0.3
        elif kind == "metal":
            o = shreds(rs, rs.uniform(0.2, 0.55), rs.uniform(0.18, 0.42), MAT[rs.choice(("s_tin", "s_rust2", "paint_old", "s_steelplate"))], rs.choice(PAINT_COLS))
            o.rotation_euler = (rs.uniform(-0.5, 0.5), rs.uniform(-0.5, 0.5), rz); z += 0.05
        else:
            o = shreds(rs, rs.uniform(0.15, 0.3), rs.uniform(0.1, 0.2), MAT["tire"]); o.rotation_euler = (rs.uniform(-0.6, 0.6), rs.uniform(-0.6, 0.6), rz); z += 0.03
        o.location = (px, -py, z)
        coll.objects.link(o)


def damage_pose(piece, pose, rs, stage):
    """Hasar aşamasına göre parçayı yerinde bırak / eğ / devir / kır. ('keep'|'tilt'|'fall'|'break'|'crack', yeni poz)."""
    x, y, z, rx, ry, rz = pose
    hnorm = min(1.0, (z + piece.height * 0.5) / 1.6)
    r = rs.random() * 0.55 + (1.0 - hnorm) * 0.45     # yüksekteki parçalar önce düşer
    th_fall = [0.0, 0.33, 0.62, 0.95][stage]
    th_break = [0.0, 0.05, 0.3, 0.7][stage]
    th_tilt = [0.0, 0.6, 0.8, 1.0][stage]
    if piece.fall == "none2":         # ağır bariyer: kayar, yan yatar, yıkıkta parçalanır
        if stage == 0:
            return "keep", pose
        if stage == 1:
            return "tilt", (x + rs.uniform(-0.12, 0.06), y, 0, rx, ry + rs.uniform(-0.1, 0.05), rz + rs.uniform(-0.14, 0.14))
        if stage == 2:
            return ("fall", (x - 0.25, y, 0.3, rx, -1.35, rz + rs.uniform(-0.2, 0.2))) if rs.random() < 0.45 else ("tilt", (x + rs.uniform(-0.2, 0.15), y, -0.04, rs.uniform(-0.12, 0.12), rs.uniform(-0.25, 0.12), rz + rs.uniform(-0.35, 0.35)))
        return ("break", pose) if rs.random() < 0.5 else ("fall", (x - 0.1, y, 0.12, rs.uniform(-0.1, 0.1), -1.5, rz + rs.uniform(-0.5, 0.5)))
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
        o = curve_obj("wire", [(x, -y, z) for x, y, z in sp], 0.0065, MAT["wire"])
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


# ------------------------------------------------------------------ ışık: ön sahnenin gündüzü ve gecesi
sun = link(bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")))
world = bpy.data.worlds.new("world"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; bg = wn["Background"]
night_objs = []


def lamp(p, e, colr, soft=0.25):
    ld = bpy.data.lights.new("pl", "POINT"); ld.energy = e; ld.color = colr; ld.shadow_soft_size = soft
    o = link(bpy.data.objects.new("pl", ld)); o.location = (p[0], -p[1], p[2]); night_objs.append(o)


def spot(p, at, e, size, colr, blend=0.7, soft=0.15):
    ld = bpy.data.lights.new("sp", "SPOT"); ld.energy = e; ld.color = colr; ld.spot_size = math.radians(size); ld.spot_blend = blend; ld.shadow_soft_size = soft
    o = link(bpy.data.objects.new("sp", ld)); o.location = (p[0], -p[1], p[2])
    o.rotation_euler = (o.location - Vector((at[0], -at[1], at[2]))).to_track_quat("Z", "Y").to_euler(); night_objs.append(o)


# hattaki yerel ışıkların ortalaması (parçalar hattın herhangi bir yerinde durabilir): kule ve teras ışıldağı, avlu lambaları
spot((-2.6, -4.6, 5.0), (3.5, 1.5, 0.0), 9000, 95, (1.0, 0.9, 0.74))
spot((-6.2, 5.6, 5.0), (3.0, -1.0, 0.0), 6500, 80, (0.86, 0.93, 1.0))
lamp((-2.6, 1.6, 2.3), 190, (1.0, 0.64, 0.34))
lamp((3.6, 2.4, 1.3), 330, (1.0, 0.42, 0.14))


def sun_from(uu, vv, elev):
    d = (uu * Vector((A, A, 0)) + vv * Vector((A, -A, 0))).normalized()
    sun.rotation_euler = Vector((d.x * math.cos(elev), d.y * math.cos(elev), math.sin(elev))).to_track_quat("Z", "Y").to_euler()


sky = wn.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_disc = False; sky.sun_elevation = math.radians(31)
hdr = os.path.join(TEX_DIR, "hdri", "moonlit_golf.hdr")
im = bpy.data.images.load(hdr); px_ = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4)
lum = float((px_[:, 0] * 0.2126 + px_[:, 1] * 0.7152 + px_[:, 2] * 0.0722).mean())
env = wn.new("ShaderNodeTexEnvironment"); env.image = im
tint = wn.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs[0].default_value = 1.0; tint.inputs[7].default_value = (0.75, 0.85, 1.25, 1)
world.node_tree.links.new(env.outputs[0], tint.inputs[6])


def light_mode(mode):
    L = world.node_tree.links
    if mode == "d":
        sun_from(0.8, 0.6, math.radians(31))
        sun.data.energy = 7.0; sun.data.color = (1.0, 0.8, 0.58); sun.data.angle = math.radians(1.0)
        L.new(sky.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.17
        sc.view_settings.exposure = -0.5
    else:
        sun_from(-0.4, 0.6, math.radians(38))
        sun.data.energy = 1.6; sun.data.color = (0.5, 0.62, 1.0); sun.data.angle = math.radians(0.8)
        L.new(tint.outputs[2], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.034 / max(lum, 1e-5)
        sc.view_settings.exposure = -0.95
    for o in night_objs:
        o.hide_render = mode == "d"


# ------------------------------------------------------------------ render: her bileşimi kur, gündüz ve gece çiz, sil
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.use_persistent_data = True
pivot = bpy.data.objects.new("root", None); sc.collection.objects.link(pivot)
pivot.rotation_euler = (0, 0, -ROT)
for o in night_objs:
    o.parent = pivot
pts = [project(xx * PX, yy * PX, zz * PX) for xx in (-1.5, 1.7) for yy in (-SEG / 2 - 0.45, SEG / 2 + 0.45) for zz in (0, 2.0)]
sx0 = math.floor(min(p[0] for p in pts)); sx1 = math.ceil(max(p[0] for p in pts))
sy0 = math.floor(min(p[1] for p in pts)); sy1 = math.ceil(max(p[1] for p in pts))
W, H = sx1 - sx0, sy1 - sy0
setup_camera(sx0, sy0, W, H, args.scale)
fw, fh = sc.render.resolution_x, sc.render.resolution_y
names = ["%s_%d_%d" % (t, st, v) for t in TIERS for st in range(STAGES) for v in range(VARIANTS)]
names += ["wire_%d_%d" % (st, v) for st in range(STAGES) for v in range(WIRE_VARIANTS)]
only = args.only.split(",") if args.only else None
modes = args.modes.split(",")
meta = {"seg_m": SEG, "seg_px": SEG * PX, "frame": [fw, fh], "scale": args.scale, "anchor": [-sx0 * args.scale, -sy0 * args.scale],
        "tiers": TIERS, "stages": STAGES, "variants": VARIANTS, "wire_variants": WIRE_VARIANTS, "names": names}
json.dump(meta, open(os.path.join(args.out, "barricade.json"), "w"), indent=1)
for name in names:
    if only and not any(name.startswith(o) for o in only):
        continue
    if all(os.path.exists(os.path.join(args.out, "%s_%s.png" % (name, m_))) for m_ in modes):
        continue      # yarıda kalan işi sürdür
    p_ = name.split("_")
    coll = build_wire(int(p_[1]), int(p_[2])) if p_[0] == "wire" else build_combo(p_[0], int(p_[1]), int(p_[2]))
    for ob in coll.objects:
        if ob.parent is None:
            ob.parent = pivot
    bpy.context.view_layer.update()
    for m_ in modes:
        light_mode(m_)
        render(os.path.join(args.out, "%s_%s.png" % (name, m_)), args.samples)
    for ob in list(coll.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.collections.remove(coll)
    for me in [m_ for m_ in bpy.data.meshes if m_.users == 0]:
        bpy.data.meshes.remove(me)
    for cu in [c for c in bpy.data.curves if c.users == 0]:
        bpy.data.curves.remove(cu)
print("DONE", fw, "x", fh, flush=True)
