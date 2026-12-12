"""Son Tren: Haydarpaşa — siper parçaları: 5 kademe x 4 hasar aşaması x 2 çeşit, ayrıca dikenli tel hattı.

Kademe 0 hurda (lastik, kalas, sac, palet), 1 tahta perde, 2 kum torbası, 3 beton bariyer, 4 çelik levha.
Hasar 0 sağlam, 1 hasarlı (üstten parçalar düşmüş), 2 ağır hasarlı, 3 yıkık (yerde enkaz).
Her parça siper hattı boyunca 2.3 m'lik bir segmenttir; oyun hattı bu segmentlerle döşer.
Çıktı: assets/barricade/barricade.png (atlas) + barricade.json (kare dikdörtgenleri, çapa noktası).

Kullanım: python build_barricade.py --out assets/barricade [--scale 1.5] [--samples 40]
"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--scale", type=float, default=1.5)
ap.add_argument("--samples", type=int, default=40)
ap.add_argument("--only", default="")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(args.out, exist_ok=True)
SEG = 2.3            # segment boyu (m), hat boyunca (yerel y)
TIERS = ["hurda", "tahta", "kum", "beton", "celik"]
STAGES = 4
VARIANTS = 2


# ------------------------------------------------------------------ malzemeler (nesne uzayı dokular: parçalar döndükçe doku da döner)
def omat(name, base, rough=0.8, metal=0.0, scale=6.0, amt=0.4, bump=0.5, objcolor=False, wave=None, weave=False):
    b = MB(name)
    tc = b.node("ShaderNodeTexCoord")
    p = tc.outputs["Object"]
    n = b.node("ShaderNodeTexNoise", i_Scale=scale, i_Detail=8.0)
    b.link(p, n.inputs["Vector"])
    if objcolor:
        oi = b.objinfo()
        basecol = oi.outputs["Color"]
    else:
        basecol = base
    dark = b.node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    dark.inputs[0].default_value = 1.0
    b.link(b.ramp(n.outputs["Fac"], [(0.3, (1 - amt, 1 - amt, 1 - amt)), (0.7, (1, 1, 1))]), dark.inputs[7])
    if objcolor:
        tint = b.node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); tint.inputs[0].default_value = 1.0
        tint.inputs[6].default_value = (*base, 1)
        b.link(basecol, tint.inputs[7])
        b.link(tint.outputs[2], dark.inputs[6])
    else:
        dark.inputs[6].default_value = (*base, 1)
    col = dark.outputs[2]
    h = n.outputs["Fac"]
    if wave:
        w = b.node("ShaderNodeTexWave", i_Scale=wave, i_Distortion=3.0, i_Detail=4.0)
        w.bands_direction = "Z"
        b.link(p, w.inputs["Vector"])
        h = b.math("ADD", b.math("MULTIPLY", w.outputs["Fac"], 1.0), b.math("MULTIPLY", n.outputs["Fac"], 0.5))
        col = b.mix(b.math("MULTIPLY", w.outputs["Fac"], 0.25), col, (0.12, 0.08, 0.05))
    if weave:
        w1 = b.node("ShaderNodeTexWave", i_Scale=70.0); w1.wave_type = "BANDS"; w1.bands_direction = "X"
        w2 = b.node("ShaderNodeTexWave", i_Scale=70.0); w2.wave_type = "BANDS"; w2.bands_direction = "Y"
        b.link(p, w1.inputs["Vector"]); b.link(p, w2.inputs["Vector"])
        h = b.math("ADD", b.math("MULTIPLY", w1.outputs["Fac"], w2.outputs["Fac"]), b.math("MULTIPLY", n.outputs["Fac"], 1.5))
    b.set("Base Color", col)
    b.set("Roughness", rough)
    b.set("Metallic", metal)
    b.bump(h, bump, 0.01)
    return b.mat


def mat_corrugated():
    b = MB("corrugated")
    tc = b.node("ShaderNodeTexCoord"); p = tc.outputs["Object"]
    w = b.node("ShaderNodeTexWave", i_Scale=14.0); w.wave_type = "BANDS"; w.bands_direction = "X"; w.wave_profile = "SIN"
    b.link(p, w.inputs["Vector"])
    n = b.node("ShaderNodeTexNoise", i_Scale=3.0, i_Detail=10.0); b.link(p, n.inputs["Vector"])
    rust = b.ramp(n.outputs["Fac"], [(0.45, (0, 0, 0)), (0.62, (1, 1, 1))])
    col = b.mix(rust, (0.42, 0.44, 0.43), (0.3, 0.12, 0.05))
    b.set("Base Color", col)
    b.set("Metallic", b.math("SUBTRACT", 0.8, b.math("MULTIPLY", rust, 0.7)))
    b.set("Roughness", b.math("ADD", 0.4, b.math("MULTIPLY", rust, 0.5)))
    b.bump(w.outputs["Fac"], 1.0, 0.04)
    return b.mat


MAT = {
    "burlap": omat("burlap", (0.58, 0.47, 0.29), 0.95, scale=4, amt=0.35, bump=0.6, weave=True),
    "burlap2": omat("burlap2", (0.44, 0.42, 0.26), 0.95, scale=4, amt=0.35, bump=0.6, weave=True),
    "sand": omat("sand", (0.5, 0.43, 0.3), 1.0, scale=20, amt=0.3, bump=0.8),
    "wood": omat("wood", (0.37, 0.26, 0.15), 0.85, scale=3, amt=0.35, bump=0.4, objcolor=True, wave=1.5),
    "wood_raw": omat("woodraw", (0.55, 0.42, 0.26), 0.8, scale=3, amt=0.3, bump=0.4, wave=1.5),
    "tire": omat("tire", (0.025, 0.025, 0.025), 0.85, scale=30, amt=0.3, bump=0.6),
    "corr": mat_corrugated(),
    "rust": omat("rust", (0.26, 0.11, 0.05), 0.85, 0.3, scale=8, amt=0.5, bump=0.7),
    "concrete": omat("concrete", (0.56, 0.55, 0.52), 0.9, scale=7, amt=0.35, bump=0.6),
    "concrete_stripe": omat("concstripe", (0.6, 0.12, 0.08), 0.8, scale=7, amt=0.4, bump=0.5),
    "steel": omat("steel", (0.2, 0.23, 0.17), 0.55, 0.6, scale=4, amt=0.4, bump=0.4),
    "iron": omat("iron", (0.06, 0.06, 0.06), 0.45, 0.8, scale=8, amt=0.3, bump=0.3),
    "paint": omat("junkpaint", (1.0, 1.0, 1.0), 0.6, scale=5, amt=0.4, bump=0.3, objcolor=True),
    "wire": omat("wire", (0.35, 0.35, 0.33), 0.35, 0.9, scale=20, amt=0.3, bump=0.1),
}


def solidify(o, mats=None):
    if mats:
        for mt in mats:
            o.data.materials.append(mt)
    return o


def cube(name, sx, sy, sz, mat, bevel=0.0, seg=2):
    """Merkezi yerelde (0,0,sz/2) olan kutu (Blender metre)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z = v.co.z * sz + sz / 2
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    if bevel:
        md = o.modifiers.new("bv", "BEVEL"); md.width = bevel; md.segments = seg
    return o


def torus(name, R, r, mat):
    bm = bmesh.new()
    seg, rs = 28, 12
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ring = []
        for j in range(rs):
            b_ = 2 * math.pi * j / rs
            # lastik kesiti: yassı oval
            x = (R + r * math.cos(b_)) * math.cos(a)
            y = (R + r * math.cos(b_)) * math.sin(a)
            z = r * 0.75 * math.sin(b_)
            ring.append(bm.verts.new((x, y, z)))
        verts.append(ring)
    for i in range(seg):
        for j in range(rs):
            bm.faces.new((verts[i][j], verts[(i + 1) % seg][j], verts[(i + 1) % seg][(j + 1) % rs], verts[i][(j + 1) % rs]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    me.materials.append(mat)
    return bpy.data.objects.new(name, me)


def sandbag_obj(mat, flat=1.0):
    o = cube("bag", 0.62, 0.36, 0.19 * flat, mat)
    o.location.z = 0
    # kenarlar keskin kalsın diye önce eğim, sonra yumuşatma: yastık biçimi, yuvarlak taş değil
    bv = o.modifiers.new("bv", "BEVEL"); bv.width = 0.035; bv.segments = 1
    md = o.modifiers.new("s", "SUBSURF"); md.levels = 2; md.render_levels = 2
    cast = o.modifiers.new("c", "CAST"); cast.factor = 0.08
    dis = o.modifiers.new("d", "DISPLACE"); tex = bpy.data.textures.new("t", "CLOUDS"); tex.noise_scale = 0.12
    dis.texture = tex; dis.strength = 0.025
    for poly in o.data.polygons:
        poly.use_smooth = True
    return o


def jersey(mat, stripe, L=2.0):
    """New Jersey beton bariyer profili (x kesit, y boyunca çekilir)."""
    prof = [(-0.3, 0), (0.3, 0), (0.3, 0.08), (0.2, 0.3), (0.09, 0.8), (-0.09, 0.8), (-0.2, 0.3), (-0.3, 0.08)]
    bm = bmesh.new()
    a = [bm.verts.new((x, -L / 2, z)) for x, z in prof]
    b_ = [bm.verts.new((x, L / 2, z)) for x, z in prof]
    n = len(prof)
    bm.faces.new(a[::-1]); bm.faces.new(b_)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b_[j], b_[i]))
    me = bpy.data.meshes.new("jersey"); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new("jersey", me)
    md = o.modifiers.new("bv", "BEVEL"); md.width = 0.015; md.segments = 2
    return o


# ------------------------------------------------------------------ parça sistemi
class Piece:
    """Bir parça: kök boş nesne + çocuk nesneler. pose=(x, y, z, rx, ry, rz) metre/radyan (yerel sahne, x düşmana doğru).
    lie: devrilince yerde kalınlığın yarısı; height: ayakta yüksekliği; kind: kırılınca bırakılan enkaz türü."""
    def __init__(self, objs, pose, height, lie, kind, fall="tip"):
        self.objs, self.pose, self.height, self.lie, self.kind, self.fall = objs, pose, height, lie, kind, fall


def place(coll, piece, pose):
    root = bpy.data.objects.new("piece", None)
    coll.objects.link(root)
    x, y, z, rx, ry, rz = pose
    root.location = (x, -y, z)
    root.rotation_euler = (rx, ry, rz)
    for o in piece.objs:
        oc = o.copy()
        if o.data is not None:
            oc.data = o.data   # aynı ağ, kopya nesne
        coll.objects.link(oc)
        oc.parent = root
    return root


def debris(coll, kind, x, y, rs, n=6):
    """Kırılan parçadan kalan küçük enkaz: kıymık, sac parçası, kum yığını, beton topağı."""
    for i in range(n):
        px, py = x + rs.uniform(-0.6, 0.9), y + rs.uniform(-0.6, 0.6)
        if kind == "wood":
            o = cube("splinter", rs.uniform(0.04, 0.09), rs.uniform(0.15, 0.5), 0.02, MAT["wood_raw"])
            o.rotation_euler = (0, 0, rs.uniform(0, 3.14))
        elif kind == "sand":
            o = cube("sandpile", 1, 1, 1, MAT["sand"])
            md = o.modifiers.new("s", "SUBSURF"); md.levels = 2; md.render_levels = 2
            s = rs.uniform(0.25, 0.5)
            o.scale = (s, s * rs.uniform(0.7, 1.2), s * 0.22)
            for poly in o.data.polygons:
                poly.use_smooth = True
            o.location = (px, -py, -s * 0.05)
            coll.objects.link(o)
            continue
        elif kind == "concrete":
            o = cube("chunk", rs.uniform(0.08, 0.2), rs.uniform(0.08, 0.2), rs.uniform(0.05, 0.14), MAT["concrete"], bevel=0.01)
            o.rotation_euler = (rs.uniform(0, 1), rs.uniform(0, 1), rs.uniform(0, 3))
        elif kind == "metal":
            o = cube("scrap", rs.uniform(0.1, 0.3), rs.uniform(0.1, 0.3), 0.01, MAT["corr"])
            o.rotation_euler = (rs.uniform(-0.2, 0.2), rs.uniform(-0.2, 0.2), rs.uniform(0, 3))
        else:
            o = cube("bit", rs.uniform(0.05, 0.12), rs.uniform(0.05, 0.12), rs.uniform(0.03, 0.06), MAT["tire"])
        o.location = (px, -py, 0)
        coll.objects.link(o)


# ------------------------------------------------------------------ kademe tasarımları: her biri Piece listesi + ayaktaki pozları döndürür
def tire_piece(standing=False):
    t = torus("tire", 0.29, 0.11, MAT["tire"])
    if standing:
        return Piece([t], None, 0.8, 0.09, "rubber", fall="flat")
    t.location.z = 0.085
    return Piece([t], None, 0.17, 0.085, "rubber", fall="slide")


def plank_piece(L, w=0.2, th=0.035, color=None):
    o = cube("plank", th, w, L, MAT["wood"], bevel=0.004)
    o.color = (*(color or (0.8, 0.75, 0.7)), 1)
    return Piece([o], None, L, th / 2, "wood")


def hplank_piece(L, w=0.2, th=0.035, color=None):
    o = cube("hplank", th, L, w, MAT["wood"], bevel=0.004)
    o.location.z = -w / 2
    o.color = (*(color or (0.8, 0.75, 0.7)), 1)
    return Piece([o], None, w, th / 2, "wood")


def sheet_piece(w, h):
    o = cube("sheet", 0.012, w, h, MAT["corr"])
    return Piece([o], None, h, 0.01, "metal")


def pallet_piece():
    objs = []
    for k in range(5):
        o = cube("slat", 0.022, 0.1, 1.2, MAT["wood"]); o.location = (0, -0.5 + k * 0.25, 0); o.color = (0.95, 0.85, 0.7, 1); objs.append(o)
    for zz in (0.08, 0.55, 1.02):
        o = cube("stringer", 0.1, 1.15, 0.09, MAT["wood"]); o.location = (-0.06, 0, zz); o.color = (0.85, 0.75, 0.6, 1); objs.append(o)
    return Piece(objs, None, 1.2, 0.08, "wood")


def door_piece(color):
    o = cube("door", 0.04, 0.85, 1.95, MAT["paint"], bevel=0.005); o.color = (*color, 1)
    k = cube("knob", 0.05, 0.05, 0.05, MAT["iron"]); k.location = (0.03, 0.3, 0.95)
    return Piece([o, k], None, 1.95, 0.03, "wood")


def bag_piece(mat):
    return Piece([sandbag_obj(mat)], None, 0.2, 0.0, "sand", fall="slide")


def post_piece(h, r=0.06):
    o = cube("post", r * 2, r * 2, h, MAT["wood"], bevel=0.01); o.color = (0.75, 0.68, 0.6, 1)
    return Piece([o], None, h, r, "wood")


def jersey_piece():
    j = jersey(MAT["concrete"], MAT["concrete_stripe"])
    st = cube("stripe", 0.01, 1.95, 0.08, MAT["concrete_stripe"]); st.location = (0.17, 0, 0.42); st.rotation_euler = (0, -0.22, 0)
    return Piece([j, st], None, 0.8, 0.3, "concrete", fall="crack")


def steel_plate_piece(w, h):
    o = cube("plate", 0.025, w, h, MAT["steel"], bevel=0.004)
    objs = [o]
    for zz in (0.1, h - 0.1):
        for yy in (-w / 2 + 0.06, w / 2 - 0.06):
            r = cube("rivet", 0.02, 0.03, 0.03, MAT["iron"]); r.location = (0.015, yy, zz); objs.append(r)
    sl = cube("slit", 0.03, w * 0.4, 0.06, MAT["iron"]); sl.location = (0.004, 0, h * 0.72); objs.append(sl)
    return Piece(objs, None, h, 0.015, "metal")


def ibeam_piece(h):
    objs = [cube("web", 0.12, 0.012, h, MAT["rust"])]
    for xx in (-0.06, 0.06):
        f = cube("flange", 0.012, 0.12, h, MAT["rust"]); f.location = (xx, 0, 0); objs.append(f)
    return Piece(objs, None, h, 0.06, "metal")


def hedgehog_piece():
    objs = []
    for (rx, ry) in ((0.95, 0), (-0.95, 0), (0, 0.95)):
        o = cube("hh", 0.1, 0.1, 1.5, MAT["rust"])
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -0.75))
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(ry, 3, "Y"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.55))
        bm.to_mesh(o.data); bm.free()
        objs.append(o)
    return Piece(objs, None, 1.1, 0.35, "metal", fall="none")


def junk_pieces(rs):
    c = []
    ch = cube("chairseat", 0.42, 0.42, 0.04, MAT["paint"]); ch.location.z = 0.42; ch.color = (0.6, 0.12, 0.08, 1)
    bk = cube("chairback", 0.04, 0.42, 0.45, MAT["paint"]); bk.location = (-0.2, 0, 0.45); bk.color = (0.6, 0.12, 0.08, 1)
    legs = []
    for sx in (-0.18, 0.18):
        for sy in (-0.18, 0.18):
            l_ = cube("leg", 0.03, 0.03, 0.42, MAT["iron"]); l_.location = (sx, sy, 0); legs.append(l_)
    c.append(Piece([ch, bk] + legs, None, 0.9, 0.2, "metal"))
    cr = cube("crate", 0.5, 0.6, 0.45, MAT["wood"], bevel=0.01); cr.color = (0.9, 0.8, 0.6, 1)
    c.append(Piece([cr], None, 0.45, 0.22, "wood", fall="slide"))
    bu = bpy.data.objects.new("bucket", None)
    return c


def build_tier(tier, rs):
    """(Piece, pose) listesi. Yerel: x düşmana doğru (+), y hat boyunca, z yukarı; segment y ∈ [-SEG/2, SEG/2]."""
    out = []
    H = SEG / 2
    if tier == "hurda":
        for yy in (-0.78, 0.05, 0.85):
            n = rs.choice((2, 3, 3))
            for k in range(n):
                out.append((tire_piece(), (rs.uniform(-0.05, 0.1), yy + rs.uniform(-0.08, 0.08), k * 0.17, 0, 0, rs.uniform(0, 3))))
        out.append((door_piece(rs.choice([(0.25, 0.32, 0.2), (0.45, 0.4, 0.3), (0.2, 0.25, 0.35)])), (0.3, rs.uniform(-0.6, -0.2), 0, 0, -0.35, rs.uniform(-0.15, 0.15))))
        out.append((sheet_piece(1.0, 1.1), (0.3, rs.uniform(0.3, 0.6), 0, 0.05, -0.42, 0.1)))
        out.append((pallet_piece(), (-0.25, rs.uniform(-0.2, 0.4), 0, 0, 0.15, 0)))
        for k in range(3):
            out.append((plank_piece(rs.uniform(1.2, 1.7), rs.uniform(0.12, 0.22), color=(rs.uniform(0.6, 1), rs.uniform(0.55, 0.9), 0.6)),
                        (0.28 + rs.uniform(-0.05, 0.08), rs.uniform(-1.0, 1.0), 0, rs.uniform(-0.2, 0.2), -0.45 + rs.uniform(-0.1, 0.1), rs.uniform(-0.3, 0.3))))
        for p in junk_pieces(rs):
            out.append((p, (rs.uniform(-0.6, -0.3), rs.uniform(-0.9, 0.9), 0, 0, 0, rs.uniform(0, 3))))
    elif tier == "tahta":
        for yy in (-H + 0.12, -0.38, 0.38, H - 0.12):
            out.append((post_piece(1.55), (-0.08, yy, 0, 0, rs.uniform(-0.04, 0.04), 0)))
        for k in range(6):
            col = (rs.uniform(0.6, 1.0), rs.uniform(0.55, 0.85), rs.uniform(0.45, 0.65))
            out.append((hplank_piece(SEG + rs.uniform(-0.15, 0.05), 0.2, color=col), (0.0, rs.uniform(-0.05, 0.05), 0.25 + k * 0.215, rs.uniform(-0.03, 0.03), 0, 0)))
        out.append((plank_piece(1.7, 0.15), (-0.35, -0.5, 0, 0, 0.5, 0)))
        out.append((plank_piece(1.7, 0.15), (-0.35, 0.6, 0, 0, 0.5, 0)))
        for yy in (-0.75, 0.0, 0.75):
            out.append((tire_piece(), (0.32, yy + rs.uniform(-0.05, 0.05), 0, 0, 0, rs.uniform(0, 3))))
        for k in range(4):
            out.append((bag_piece(MAT["burlap"]), (0.3, -0.95 + k * 0.62, 0.17 if k % 2 else 0.17, 0, 0, 1.5708 + rs.uniform(-0.1, 0.1))))
    elif tier == "kum":
        for layer in range(5):
            off = 0.31 if layer % 2 else 0.0
            for row, xx in ((0, 0.2), (1, -0.18)):
                if layer >= 4 and row == 1:
                    continue
                yy = -H + 0.31 + off
                while yy < H - 0.2:
                    m_ = MAT["burlap"] if rs.random() < 0.7 else MAT["burlap2"]
                    out.append((bag_piece(m_), (xx + rs.uniform(-0.03, 0.03), yy, layer * 0.17, rs.uniform(-0.04, 0.04), rs.uniform(-0.04, 0.04), rs.uniform(-0.08, 0.08))))
                    yy += 0.62
        for yy in (-0.9, 0.0, 0.9):
            out.append((post_piece(1.1, 0.05), (-0.42, yy, 0, 0, 0, 0)))
        out.append((hplank_piece(SEG, 0.25), (-0.36, 0, 0.55, 0, 0, 0)))
    elif tier == "beton":
        out.append((jersey_piece(), (0.05, 0.0, 0, 0, 0, rs.uniform(-0.03, 0.03))))
        for layer in range(2):
            off = 0.31 if layer % 2 else 0.0
            yy = -H + 0.31 + off
            while yy < H - 0.2:
                out.append((bag_piece(MAT["burlap"] if rs.random() < 0.6 else MAT["burlap2"]), (-0.02, yy, 0.8 + layer * 0.16, 0, 0, rs.uniform(-0.1, 0.1))))
                yy += 0.62
        for yy in (-0.85, 0.85):
            out.append((tire_piece(), (0.55, yy, 0, 0, 0, 0)))
            out.append((tire_piece(), (0.55, yy, 0.17, 0, 0, 1)))
    elif tier == "celik":
        for yy in (-H + 0.1, 0.0, H - 0.1):
            out.append((ibeam_piece(1.8), (-0.12, yy, 0, 0, 0, 0)))
        for yy in (-0.575, 0.575):
            out.append((steel_plate_piece(1.12, 1.6), (0.0, yy + rs.uniform(-0.02, 0.02), 0.05, 0, rs.uniform(-0.02, 0.02), 0)))
        out.append((jersey_piece(), (-0.5, 0.0, 0, 0, 0, 0)))
        out.append((hedgehog_piece(), (0.9, rs.uniform(-0.4, 0.4), 0, 0, 0, rs.uniform(0, 1))))
        for k in range(3):
            out.append((bag_piece(MAT["burlap2"]), (0.28, -0.7 + k * 0.7, 0, 0, 0, 1.5708)))
    return out


def damage_pose(piece, pose, rs, stage):
    """Hasar aşamasına göre parçayı yerinde bırak / eğ / devir / kır. ('keep'|'tilt'|'fall'|'break', yeni poz)."""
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
        d = 1 if rs.random() < 0.6 else -1        # çoğu siperin önüne/arkasına devrilir
        if piece.fall in ("slide",):
            nz = max(0.0, z - 0.17 * rs.randint(1, 3)) if z > 0.05 else 0.0
            return "fall", (x + d * rs.uniform(0.2, 0.7), y + rs.uniform(-0.3, 0.3), nz * 0.3, rs.uniform(-0.2, 0.2), rs.uniform(-0.25, 0.25), rz + rs.uniform(-0.8, 0.8))
        if piece.fall == "flat":
            return "fall", (x + d * rs.uniform(0.2, 0.6), y + rs.uniform(-0.3, 0.3), 0.0, 0, 0, rs.uniform(0, 3))
        if piece.fall == "crack":
            return "crack", (x, y, 0, rs.uniform(-0.05, 0.05), d * rs.uniform(0.15, 0.35), rz + rs.uniform(-0.2, 0.2))
        return "fall", (x + d * (piece.height * 0.5 + rs.uniform(0.0, 0.3)), y + rs.uniform(-0.4, 0.4), piece.lie,
                        rs.uniform(-0.15, 0.15), d * (1.5708 - rs.uniform(0.0, 0.25)), rz + rs.uniform(-0.6, 0.6))
    if r < th_tilt:
        return "tilt", (x + rs.uniform(-0.05, 0.08), y + rs.uniform(-0.05, 0.05), z * (0.97 if stage else 1), rx + rs.uniform(-0.12, 0.12), ry + rs.uniform(-0.18, 0.12), rz + rs.uniform(-0.15, 0.15))
    return "keep", pose


def build_combo(tier, stage, variant):
    coll = bpy.data.collections.new("%s_%d_%d" % (tier, stage, variant))
    sc.collection.children.link(coll)
    rs = random.Random(1000 + TIERS.index(tier) * 100 + variant)
    items = build_tier(tier, rs)
    rd = random.Random(5000 + TIERS.index(tier) * 100 + variant * 10 + stage)
    fallen_height = {}
    for piece, pose in items:
        act, np_ = damage_pose(piece, pose, rd, stage)
        if act == "break":
            debris(coll, piece.kind, pose[0], pose[1], rd, n=rd.randint(3, 7))
            continue
        if act == "crack":
            # beton bariyer ikiye ayrılır: iki yarım + topaklar
            for s, dy in ((-1, -0.55), (1, 0.55)):
                half = Piece(piece.objs, None, piece.height, piece.lie, piece.kind)
                root = place(coll, half, (np_[0] + rd.uniform(-0.05, 0.1), pose[1] + dy * 0.1, 0, np_[3], np_[4] * s, np_[5] + s * 0.15))
                root.scale = (1, 0.48, 1)
                root.location.y = -(pose[1] + dy)
            debris(coll, "concrete", pose[0], pose[1], rd, n=8)
            continue
        place(coll, piece, np_)
        if act == "fall" and stage >= 2 and rd.random() < 0.4:
            debris(coll, piece.kind, np_[0], np_[1], rd, n=2)
    if stage >= 1:
        # zemin tozu / sıyrık izleri: alçak, yassı toz yığınları
        for i in range(stage * 2):
            o = cube("dust", 1, 1, 1, MAT["sand"] if tier in ("kum", "tahta", "hurda") else MAT["concrete"])
            md = o.modifiers.new("s", "SUBSURF"); md.levels = 2; md.render_levels = 2
            s = rd.uniform(0.25, 0.45)
            o.scale = (s, s * 1.4, 0.03)
            o.location = (rd.uniform(-0.3, 0.6), -rd.uniform(-1.0, 1.0), -0.01)
            coll.objects.link(o)
    return coll


def build_wire(stage, variant):
    """Concertina dikenli tel: helis bobin + kazıklar. Hasarda bobin ezilir, kopar, kazıklar devrilir."""
    coll = bpy.data.collections.new("wire_%d_%d" % (stage, variant))
    sc.collection.children.link(coll)
    rd = random.Random(9000 + stage * 10 + variant)
    R = 0.42
    turns = 9
    cut = [None, None, (0.55, 0.62), (0.2, 0.75)][stage]
    sag = [0.0, 0.12, 0.3, 0.55][stage]
    pts = []
    n = turns * 24
    segs = []
    cur = []
    for i in range(n + 1):
        t = i / n
        if cut and cut[0] < t < cut[1]:
            if cur:
                segs.append(cur); cur = []
            continue
        a = 2 * math.pi * turns * t
        yy = -SEG / 2 + SEG * t
        squash = 1.0 - sag * (0.6 + 0.4 * math.sin(t * 7 + variant))
        x = R * math.cos(a) + rd.uniform(-0.015, 0.015)
        z = R + R * math.sin(a) * squash - (R * sag * 0.8)
        cur.append((x, yy + 0.04 * math.sin(a), max(0.02, z)))
    if cur:
        segs.append(cur)
    for sp in segs:
        cd = bpy.data.curves.new("wire", "CURVE"); cd.dimensions = "3D"; cd.bevel_depth = 0.004; cd.bevel_resolution = 1
        spl = cd.splines.new("POLY"); spl.points.add(len(sp) - 1)
        for k, (x, y, z) in enumerate(sp):
            spl.points[k].co = (x, -y, z, 1)
        o = bpy.data.objects.new("wire", cd); o.data.materials.append(MAT["wire"])
        coll.objects.link(o)
        # dikenler
        for k in range(0, len(sp), 3):
            x, y, z = sp[k]
            b = cube("barb", 0.035, 0.008, 0.008, MAT["wire"]); b.location = (x, -y, z); b.rotation_euler = (rd.uniform(0, 3), rd.uniform(0, 3), rd.uniform(0, 3))
            coll.objects.link(b)
    for yy in (-0.9, 0.0, 0.9):
        p = post_piece(1.0, 0.03)
        if stage >= 2 and rd.random() < 0.5:
            place(coll, p, (rd.uniform(-0.3, 0.3), yy, 0.03, 0, rd.choice((-1, 1)) * 1.4, rd.uniform(-0.5, 0.5)))
        else:
            place(coll, p, (0.0, yy, 0, 0, rd.uniform(-0.1, 0.1) * (1 + stage), 0))
    return coll


# ------------------------------------------------------------------ render
setup_day_light()
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
combos = []
for tier in TIERS:
    for st in range(STAGES):
        for v in range(VARIANTS):
            combos.append(("%s_%d_%d" % (tier, st, v), build_combo(tier, st, v)))
for st in range(STAGES):
    for v in range(VARIANTS):
        combos.append(("wire_%d_%d" % (st, v), build_wire(st, v)))
# hepsini yerel->dünya dönüşüyle çevir
pivot = bpy.data.objects.new("root", None); sc.collection.objects.link(pivot)
for name, coll in combos:
    for ob in coll.objects:
        if ob.parent is None:
            ob.parent = pivot
pivot.rotation_euler = (0, 0, -ROT)
bpy.context.view_layer.update()
# ekran penceresi: segmentin olası tüm enkazını kapsar
pts = [project(xx * PX, yy * PX, zz * PX) for xx in (-1.6, 1.8) for yy in (-SEG / 2 - 0.4, SEG / 2 + 0.4) for zz in (0, 2.0)]
sx0 = math.floor(min(p[0] for p in pts)); sx1 = math.ceil(max(p[0] for p in pts))
sy0 = math.floor(min(p[1] for p in pts)); sy1 = math.ceil(max(p[1] for p in pts))
W, H = sx1 - sx0, sy1 - sy0
setup_camera(sx0, sy0, W, H, args.scale)
fw, fh = sc.render.resolution_x, sc.render.resolution_y
frames = {}
only = args.only.split(",") if args.only else None
for name, coll in combos:
    if only and not any(name.startswith(o) for o in only):
        continue
    for n2, c2 in combos:
        c2.hide_render = (n2 != name)
    render(os.path.join(args.out, "_tmp_" + name + ".png"), args.samples)
    frames[name] = "_tmp_" + name + ".png"
# atlas
names = list(frames.keys())
cols = 8
rows = (len(names) + cols - 1) // cols
atlas = np.zeros((rows * fh, cols * fw, 4), np.float32)
meta = {"seg_m": SEG, "seg_px": SEG * PX, "frame": [fw, fh], "scale": args.scale,
        "anchor": [-sx0 * args.scale, -sy0 * args.scale], "tiers": TIERS, "stages": STAGES, "variants": VARIANTS, "frames": {}}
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
