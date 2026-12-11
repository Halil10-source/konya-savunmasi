"""Konya – Alaaddin Tepesi gerçekçi izometrik harita render'ı.

level.json (Godot'daki level_konya.gd'den) okunur, aynı yerleşim Blender'da gerçek ölçekte 3D olarak
kurulur ve oyunun izometrik kamerasıyla Cycles ile render edilir:
  day.png    gündüz görüntüsü
  night.png  gece görüntüsü (sokak lambaları, kamp ateşi, fenerler, yanan araç)
  depth.png  sahne derinliği (16 bit, R=yüksek bayt, G=düşük bayt) – karakterlerin ağaç/duvar arkasında kalması için
  ground.png sadece zemin derinliği – kan izi gibi yer işaretlerinin engellerin altında kalması için
  iso.json   kamera ve görüntü bilgisi (Godot aynı izdüşümü kullanır)

Kullanım: python build_map.py --out DIR [--scale 0.25] [--samples 48] [--only day,night,depth]
"""
import bpy, bmesh, json, math, random, sys, os, time, zlib, struct, argparse
import numpy as np
from mathutils import Vector, Matrix

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--scale", type=float, default=1.0)
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--only", default="day,night,depth")
ap.add_argument("--crop", default="")
ap.add_argument("--level", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "level.json"))
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

L = json.load(open(args.level))
PX = L["px_per_m"]
M = 1.0 / PX
ELEV = math.radians(35.0)
CE, SE = math.cos(ELEV), math.sin(ELEV)
A = 1.0 / math.sqrt(2.0)
rnd = random.Random(7)


def g2b(x, y, z=0.0):
    return Vector((x * M, -y * M, z * M))


def vlen(x, y):
    return math.hypot(x, y)


def ddir(deg):
    return (math.cos(math.radians(deg)), math.sin(math.radians(deg)))


def lateral(dx, dy, deg):
    vx, vy = ddir(deg)
    return abs(dx * vy - dy * vx), dx * vx + dy * vy


C = L["C"]; R = L["R"]; RI = L["RI"]; H1 = L["H1"]; H2 = L["H2"]


def height_at(x, y):
    dx, dy = x - C[0], y - C[1]
    r = vlen(dx, dy)
    if r <= RI:
        return H2
    if r <= RI + L["INNER_STAIR"]:
        for a in L["INNER_STAIRS"]:
            lat, fw = lateral(dx, dy, a)
            if lat < L["INNER_GAP_HALF"] and fw > 0:
                return H2 - (r - RI) / L["INNER_STAIR"] * (H2 - H1)
    if r <= R:
        return H1
    if r <= R + L["STAIR_OUT"]:
        for m in L["mevzis"]:
            lat, fw = lateral(dx, dy, m["angle"])
            if lat < L["GAP_HALF"] and fw > 0:
                return H1 * (1.0 - (r - R) / L["STAIR_OUT"])
    return 0.0


# ------------------------------------------------------------------ sahne
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 6
sc.cycles.diffuse_bounces = 3
sc.cycles.glossy_bounces = 2
sc.cycles.transparent_max_bounces = 4
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
col = sc.collection


def link(obj, coll=None):
    (coll or col).objects.link(obj)
    return obj


def new_obj(name, mesh, coll=None):
    o = bpy.data.objects.new(name, mesh)
    return link(o, coll)


props_coll = bpy.data.collections.new("props"); col.children.link(props_coll)
ground_coll = bpy.data.collections.new("ground"); col.children.link(ground_coll)
night_coll = bpy.data.collections.new("night"); col.children.link(night_coll)


# ------------------------------------------------------------------ malzemeler
class MB:
    """Küçük düğüm yardımcısı."""
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.n = self.nt.nodes
        self.l = self.nt.links
        self.bsdf = self.n["Principled BSDF"]
        self.out = self.n["Material Output"]

    def node(self, t, **kw):
        nd = self.n.new(t)
        for k, v in kw.items():
            if k.startswith("i_"):
                key = k[2:].replace("_", " ")
                nd.inputs[key].default_value = v
            else:
                setattr(nd, k, v)
        return nd

    def link(self, a, b):
        self.l.new(a, b)

    def pos(self):
        return self.node("ShaderNodeNewGeometry").outputs["Position"]

    def noise(self, vec, scale, detail=6.0, rough=0.6):
        nd = self.node("ShaderNodeTexNoise", i_Scale=scale, i_Detail=detail, i_Roughness=rough)
        if vec is not None:
            self.link(vec, nd.inputs["Vector"])
        return nd.outputs["Fac"]

    def ramp(self, fac, stops):
        nd = self.node("ShaderNodeValToRGB")
        cr = nd.color_ramp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
            e.color = (c[0], c[1], c[2], 1.0)
        self.link(fac, nd.inputs["Fac"])
        return nd.outputs["Color"]

    def mix(self, fac, a, b):
        nd = self.node("ShaderNodeMix", data_type="RGBA")
        if isinstance(fac, float):
            nd.inputs[0].default_value = fac
        else:
            self.link(fac, nd.inputs[0])
        for i, v in ((6, a), (7, b)):
            if isinstance(v, (tuple, list)):
                nd.inputs[i].default_value = (v[0], v[1], v[2], 1.0)
            else:
                self.link(v, nd.inputs[i])
        return nd.outputs[2]

    def math(self, op, a, b=None):
        nd = self.node("ShaderNodeMath", operation=op)
        for i, v in ((0, a), (1, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                nd.inputs[i].default_value = v
            else:
                self.link(v, nd.inputs[i])
        return nd.outputs[0]

    def bump(self, h, strength=0.3, dist=0.05):
        nd = self.node("ShaderNodeBump", i_Strength=strength, i_Distance=dist)
        self.link(h, nd.inputs["Height"])
        self.link(nd.outputs["Normal"], self.bsdf.inputs["Normal"])

    def set(self, key, v):
        if isinstance(v, (tuple, list)):
            self.bsdf.inputs[key].default_value = (v[0], v[1], v[2], 1.0) if len(v) == 3 else v
        elif isinstance(v, (int, float)):
            self.bsdf.inputs[key].default_value = v
        else:
            self.link(v, self.bsdf.inputs[key])

    def objinfo(self):
        return self.node("ShaderNodeObjectInfo")

    def brick(self, vec, scale, w, h, c1, c2, mortar, msize=0.015, offset=0.5):
        nd = self.node("ShaderNodeTexBrick", offset=offset, i_Scale=scale, i_Brick_Width=w, i_Row_Height=h,
                       i_Mortar_Size=msize, i_Color1=(*c1, 1), i_Color2=(*c2, 1), i_Mortar=(*mortar, 1))
        nd.inputs["Mortar Smooth"].default_value = 0.2
        if vec is not None:
            self.link(vec, nd.inputs["Vector"])
        return nd


NIGHT_EMIT = []   # (node input, day value, night value)


def night_emit(inp, day, night):
    NIGHT_EMIT.append((inp, day, night))
    inp.default_value = day


def mat_asphalt():
    b = MB("asphalt")
    p = b.pos()
    base = b.ramp(b.noise(p, 1.4), [(0.3, (0.055, 0.055, 0.058)), (0.7, (0.10, 0.10, 0.10))])
    patches = b.ramp(b.noise(p, 0.12, 3), [(0.55, (0, 0, 0)), (0.62, (1, 1, 1))])
    patched = b.mix(patches, base, (0.035, 0.035, 0.037))
    stains = b.ramp(b.noise(p, 0.35, 4), [(0.66, (0, 0, 0)), (0.7, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", stains, 0.7), patched, (0.02, 0.018, 0.016))
    blood = b.ramp(b.noise(p, 0.6, 8, 0.7), [(0.74, (0, 0, 0)), (0.76, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", blood, 0.8), col, (0.09, 0.01, 0.008))
    vor = b.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=1.3)
    b.link(p, vor.inputs["Vector"])
    crack = b.ramp(vor.outputs["Distance"], [(0.0, (0, 0, 0)), (0.025, (1, 1, 1))])
    col = b.mix(crack, (0.015, 0.015, 0.015), col)
    b.set("Base Color", col)
    b.set("Roughness", 0.88)
    b.bump(b.math("ADD", b.noise(p, 40, 2), b.math("MULTIPLY", crack, 0.5)), 0.25, 0.02)
    return b.mat


def mat_street():
    """Şehir sokakları: eskimiş, yamalı, lekeli asfalt; kenarlarda toz ve kum."""
    b = MB("street")
    p = b.pos()
    base = b.ramp(b.noise(p, 0.9, 6), [(0.3, (0.075, 0.074, 0.072)), (0.7, (0.13, 0.125, 0.118))])
    dust = b.ramp(b.noise(p, 0.18, 4), [(0.5, (0, 0, 0)), (0.75, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", dust, 0.6), base, (0.27, 0.25, 0.21))
    patches = b.ramp(b.noise(p, 0.1, 3), [(0.58, (0, 0, 0)), (0.62, (1, 1, 1))])
    col = b.mix(patches, col, (0.045, 0.045, 0.047))
    oil = b.ramp(b.noise(p, 0.5, 5), [(0.7, (0, 0, 0)), (0.74, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", oil, 0.8), col, (0.025, 0.022, 0.02))
    vor = b.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=0.9)
    b.link(p, vor.inputs["Vector"])
    crack = b.ramp(vor.outputs["Distance"], [(0.0, (0, 0, 0)), (0.02, (1, 1, 1))])
    col = b.mix(crack, (0.02, 0.02, 0.02), col)
    b.set("Base Color", col)
    b.set("Roughness", 0.9)
    b.bump(b.math("ADD", b.noise(p, 45, 2), b.math("MULTIPLY", crack, 0.5)), 0.3, 0.02)
    return b.mat


def mat_rooftiles():
    """Kiremit çatı: sıra sıra kiremit, renk farkı, kir ve yosun."""
    b = MB("rooftiles")
    p = b.pos()
    oi = b.objinfo()
    br = b.brick(p, 6.0, 0.35, 0.18, (0.5, 0.17, 0.08), (0.42, 0.13, 0.06), (0.2, 0.08, 0.04), 0.03, 0.5)
    col = b.mix(b.math("MULTIPLY", b.noise(p, 1.5, 6), 0.5), br.outputs["Color"], (0.25, 0.2, 0.16))
    col = b.mix(b.math("MULTIPLY", oi.outputs["Random"], 0.3), col, (0.32, 0.12, 0.06))
    b.set("Base Color", col)
    b.set("Roughness", 0.75)
    b.bump(b.math("MULTIPLY", br.outputs["Fac"], -1.0), 0.6, 0.03)
    return b.mat


def mat_tiles(name, c1, c2, mortar, scale=2.2, w=0.5, h=0.5, rough=0.8, dirt=0.25):
    b = MB(name)
    p = b.pos()
    br = b.brick(p, scale, w, h, c1, c2, mortar, 0.02, 0.0)
    dirt_f = b.math("MULTIPLY", b.noise(p, 0.5, 4), dirt)
    col = b.mix(dirt_f, br.outputs["Color"], (0.12, 0.11, 0.09))
    b.set("Base Color", col)
    b.set("Roughness", rough)
    b.bump(b.math("ADD", b.math("MULTIPLY", br.outputs["Fac"], -1.0), b.math("MULTIPLY", b.noise(p, 30, 2), 0.3)), 0.4, 0.02)
    return b.mat


def mat_grass():
    b = MB("grass")
    p = b.pos()
    g = b.ramp(b.noise(p, 3.5, 8, 0.65), [(0.35, (0.045, 0.085, 0.02)), (0.65, (0.11, 0.16, 0.04))])
    dry = b.ramp(b.noise(p, 0.45, 4), [(0.55, (0, 0, 0)), (0.75, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", dry, 0.85), g, (0.26, 0.22, 0.09))
    dirt = b.ramp(b.noise(p, 1.1, 5), [(0.68, (0, 0, 0)), (0.74, (1, 1, 1))])
    col = b.mix(dirt, col, (0.16, 0.12, 0.08))
    b.set("Base Color", col)
    b.set("Roughness", 0.95)
    b.bump(b.noise(p, 90, 3), 0.6, 0.02)
    return b.mat


def cyl_coords(b):
    """Silindirik yüzeyde taş dizileri için (yay uzunluğu, yükseklik) koordinatı."""
    p = b.pos()
    sep = b.node("ShaderNodeSeparateXYZ")
    b.link(p, sep.inputs[0])
    ang = b.math("ARCTAN2", sep.outputs[1], sep.outputs[0])
    rr = b.node("ShaderNodeVectorMath", operation="LENGTH")
    comb0 = b.node("ShaderNodeCombineXYZ")
    b.link(sep.outputs[0], comb0.inputs[0]); b.link(sep.outputs[1], comb0.inputs[1])
    b.link(comb0.outputs[0], rr.inputs[0])
    arc = b.math("MULTIPLY", ang, rr.outputs["Value"])
    comb = b.node("ShaderNodeCombineXYZ")
    b.link(arc, comb.inputs[0]); b.link(sep.outputs[2], comb.inputs[1])
    # düz duvarlarda (merdiven yanları) da düzgün görünsün diye x+y eklenir
    return comb.outputs[0]


def mat_stone(name, c1, c2, scale=1.6):
    b = MB(name)
    v = cyl_coords(b)
    br = b.brick(v, scale, 0.9, 0.42, c1, c2, (0.33, 0.31, 0.27), 0.025, 0.5)
    b.link(v, br.inputs["Vector"])
    p = b.pos()
    var = b.noise(p, 3.0, 6)
    col = b.mix(b.math("MULTIPLY", var, 0.35), br.outputs["Color"], (0.3, 0.27, 0.22))
    moss = b.ramp(b.noise(p, 1.5, 6), [(0.62, (0, 0, 0)), (0.7, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", moss, 0.5), col, (0.12, 0.14, 0.07))
    stain = b.ramp(b.noise(p, 0.8, 3), [(0.6, (0, 0, 0)), (0.8, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", stain, 0.4), col, (0.08, 0.075, 0.065))
    b.set("Base Color", col)
    b.set("Roughness", 0.85)
    b.bump(b.math("ADD", b.math("MULTIPLY", br.outputs["Fac"], -1.0), b.math("MULTIPLY", b.noise(p, 12, 4), 0.5)), 0.6, 0.04)
    return b.mat


def mat_simple(name, color, rough=0.6, metal=0.0, noise_amt=0.15, nscale=6.0, bump=0.0):
    b = MB(name)
    p = b.pos()
    if noise_amt > 0:
        col = b.mix(b.math("MULTIPLY", b.noise(p, nscale, 6), noise_amt), color, (color[0] * 0.5, color[1] * 0.5, color[2] * 0.5))
        b.set("Base Color", col)
    else:
        b.set("Base Color", color)
    b.set("Roughness", rough)
    b.set("Metallic", metal)
    if bump > 0:
        b.bump(b.noise(p, 25, 4), bump, 0.01)
    return b.mat


def mat_objcolor(name, rough=0.5, metal=0.0, coat=0.0, dirt=0.3):
    """Rengi objenin 'color' özelliğinden alan paylaşılan malzeme (arabalar, yapraklar...)."""
    b = MB(name)
    oi = b.objinfo()
    p = b.pos()
    d = b.math("MULTIPLY", b.noise(p, 4.0, 6), dirt)
    rust = b.ramp(b.noise(p, 2.5, 8), [(0.6, (0, 0, 0)), (0.68, (1, 1, 1))])
    col = b.mix(d, oi.outputs["Color"], (0.12, 0.1, 0.08))
    col = b.mix(b.math("MULTIPLY", rust, dirt * 1.4), col, (0.22, 0.09, 0.03))
    b.set("Base Color", col)
    b.set("Roughness", rough)
    b.set("Metallic", metal)
    b.set("Coat Weight", coat)
    return b.mat


def mat_leaves():
    b = MB("leaves")
    oi = b.objinfo()
    p = b.pos()
    n1 = b.noise(p, 6.0, 8, 0.7)
    light = b.mix(0.5, oi.outputs["Color"], (0.35, 0.42, 0.12))
    col = b.mix(n1, b.mix(0.55, oi.outputs["Color"], (0.0, 0.0, 0.0)), light)
    vor = b.node("ShaderNodeTexVoronoi", i_Scale=9.0)
    b.link(p, vor.inputs["Vector"])
    col = b.mix(b.math("MULTIPLY", vor.outputs["Distance"], 0.8), col, (0.01, 0.02, 0.005))
    b.set("Base Color", col)
    b.set("Roughness", 0.75)
    b.set("Subsurface Weight", 0.08)
    b.bump(b.math("ADD", vor.outputs["Distance"], b.math("MULTIPLY", n1, 0.5)), 0.8, 0.15)
    return b.mat


def mat_building():
    """Apartman cephesi: sıva, kat bantları, pencereler (bazıları gece yanıyor), dükkân kepenkleri, çatı."""
    b = MB("building")
    oi = b.objinfo()
    p = b.pos()
    geo = b.node("ShaderNodeNewGeometry")
    sep = b.node("ShaderNodeSeparateXYZ"); b.link(p, sep.inputs[0])
    nsep = b.node("ShaderNodeSeparateXYZ"); b.link(geo.outputs["Normal"], nsep.inputs[0])
    nx = b.math("ABSOLUTE", nsep.outputs[0])
    is_x = b.math("GREATER_THAN", nx, 0.5)
    # cephe boyunca koordinat: x'e bakan yüzde Y, diğerlerinde X
    t = b.node("ShaderNodeMix", data_type="FLOAT")
    b.link(is_x, t.inputs[0]); b.link(sep.outputs[0], t.inputs[2]); b.link(sep.outputs[1], t.inputs[3])
    t = t.outputs[0]
    # bina tabanı objenin konumu: yerel z
    tc = b.node("ShaderNodeTexCoord")
    lsep = b.node("ShaderNodeSeparateXYZ"); b.link(tc.outputs["Object"], lsep.inputs[0])
    z = lsep.outputs[2]
    fz = b.math("FRACT", b.math("DIVIDE", z, 3.0))
    floor_i = b.math("FLOOR", b.math("DIVIDE", z, 3.0))
    fx = b.math("FRACT", b.math("DIVIDE", t, 2.7))
    col_i = b.math("FLOOR", b.math("DIVIDE", t, 2.7))
    winx = b.math("MULTIPLY", b.math("GREATER_THAN", fx, 0.22), b.math("LESS_THAN", fx, 0.78))
    winz = b.math("MULTIPLY", b.math("GREATER_THAN", fz, 0.3), b.math("LESS_THAN", fz, 0.82))
    ground_floor = b.math("LESS_THAN", floor_i, 0.5)
    win = b.math("MULTIPLY", winx, winz)
    shop = b.math("MULTIPLY", ground_floor, b.math("MULTIPLY", b.math("GREATER_THAN", fz, 0.05), b.math("LESS_THAN", fz, 0.78)))
    win = b.math("MULTIPLY", win, b.math("SUBTRACT", 1.0, ground_floor))
    # pencere başına rastgele değer
    cid = b.node("ShaderNodeCombineXYZ")
    b.link(col_i, cid.inputs[0]); b.link(floor_i, cid.inputs[1]); b.link(oi.outputs["Random"], cid.inputs[2])
    wn = b.node("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    b.link(cid.outputs[0], wn.inputs["Vector"])
    rv = wn.outputs["Value"]
    plaster = b.mix(b.math("MULTIPLY", b.noise(p, 2.0, 6), 0.35), oi.outputs["Color"], (0.3, 0.27, 0.22))
    grime = b.math("MULTIPLY", b.math("SUBTRACT", 1.0, b.math("MINIMUM", b.math("DIVIDE", z, 6.0), 1.0)), 0.35)
    plaster = b.mix(grime, plaster, (0.18, 0.16, 0.13))
    band = b.math("LESS_THAN", fz, 0.06)
    plaster = b.mix(b.math("MULTIPLY", band, 0.5), plaster, (0.5, 0.48, 0.44))
    glass = b.mix(rv, (0.03, 0.035, 0.045), (0.11, 0.12, 0.13))
    broken = b.math("GREATER_THAN", rv, 0.9)
    glass = b.mix(broken, glass, (0.01, 0.01, 0.01))
    frame_col = b.mix(win, plaster, glass)
    shutter = b.mix(b.math("GREATER_THAN", rv, 0.6), (0.35, 0.36, 0.37), (0.04, 0.04, 0.04))
    facade = b.mix(shop, frame_col, shutter)
    # çatı (üst yüz)
    roof = b.mix(b.noise(p, 3.0, 6), (0.33, 0.32, 0.3), (0.45, 0.44, 0.41))
    nz = b.math("GREATER_THAN", nsep.outputs[2], 0.5)
    colr = b.mix(nz, facade, roof)
    b.set("Base Color", colr)
    rough = b.node("ShaderNodeMix", data_type="FLOAT")
    b.link(win, rough.inputs[0]); rough.inputs[2].default_value = 0.85; rough.inputs[3].default_value = 0.12
    b.set("Roughness", rough.outputs[0])
    # gece yanan pencereler
    lit = b.math("MULTIPLY", win, b.math("LESS_THAN", rv, 0.13))
    lit = b.math("MULTIPLY", lit, b.math("SUBTRACT", 1.0, nz))
    b.set("Emission Color", b.mix(rv, (1.0, 0.62, 0.3), (1.0, 0.8, 0.55)))
    em = b.node("ShaderNodeMath", operation="MULTIPLY")
    b.link(lit, em.inputs[0])
    night_emit(em.inputs[1], 0.0, 6.0)
    b.set("Emission Strength", em.outputs[0])
    b.bump(b.math("ADD", b.math("MULTIPLY", win, -0.3), b.math("MULTIPLY", b.noise(p, 20, 3), 0.2)), 0.5, 0.05)
    return b.mat


def mat_emit(name, color, day, night):
    b = MB(name)
    b.set("Base Color", color)
    b.set("Emission Color", color)
    night_emit(b.bsdf.inputs["Emission Strength"], day, night)
    return b.mat


def mat_fire():
    b = MB("fire")
    p = b.pos()
    f = b.ramp(b.noise(p, 6.0, 4), [(0.3, (1.0, 0.25, 0.03)), (0.7, (1.0, 0.75, 0.25))])
    b.set("Base Color", (0.1, 0.05, 0.02))
    b.set("Emission Color", f)
    night_emit(b.bsdf.inputs["Emission Strength"], 6.0, 14.0)
    return b.mat


MAT = {
    "asphalt": mat_asphalt(),
    "sidewalk": mat_tiles("sidewalk", (0.42, 0.41, 0.38), (0.5, 0.49, 0.46), (0.28, 0.27, 0.25), 2.4, 0.5, 0.5),
    "paving": mat_tiles("paving", (0.55, 0.47, 0.36), (0.62, 0.55, 0.43), (0.32, 0.28, 0.22), 3.2, 0.6, 0.3, 0.8, 0.2),
    "plaza": mat_tiles("plaza", (0.6, 0.56, 0.48), (0.52, 0.49, 0.43), (0.34, 0.32, 0.28), 1.3, 0.5, 0.5, 0.8, 0.3),
    "grass": mat_grass(),
    "wall": mat_stone("wall", (0.55, 0.48, 0.38), (0.47, 0.41, 0.33)),
    "cap": mat_simple("cap", (0.64, 0.6, 0.53), 0.75, bump=0.3),
    "steps": mat_tiles("steps", (0.6, 0.57, 0.5), (0.55, 0.52, 0.46), (0.36, 0.34, 0.3), 1.0, 0.98, 0.5, 0.8, 0.3),
    "paint": mat_simple("paint", (0.85, 0.84, 0.78), 0.6, noise_amt=0.5, nscale=30),
    "yellow": mat_simple("yellowpaint", (0.75, 0.6, 0.12), 0.6, noise_amt=0.5, nscale=30),
    "curb": mat_simple("curb", (0.55, 0.54, 0.5), 0.8, bump=0.3),
    "bark": mat_simple("bark", (0.16, 0.11, 0.07), 0.9, noise_amt=0.4, nscale=20, bump=1.0),
    "leaves": mat_leaves(),
    "carpaint": mat_objcolor("carpaint", 0.35, 0.4, 0.8, 0.25),
    "carwreck": mat_objcolor("carwreck", 0.7, 0.2, 0.1, 0.9),
    "charred": mat_simple("charred", (0.03, 0.025, 0.02), 0.9, noise_amt=0.6, nscale=8),
    "glass": mat_simple("glass", (0.02, 0.025, 0.03), 0.08, noise_amt=0.0),
    "tire": mat_simple("tire", (0.02, 0.02, 0.02), 0.9, noise_amt=0.0),
    "metal": mat_simple("metal", (0.18, 0.19, 0.2), 0.5, 0.7),
    "green_metal": mat_simple("greenmetal", (0.1, 0.22, 0.12), 0.6, 0.3),
    "wood": mat_simple("wood", (0.36, 0.24, 0.13), 0.8, noise_amt=0.4, nscale=12, bump=0.6),
    "crate": mat_simple("crate", (0.45, 0.34, 0.2), 0.85, noise_amt=0.5, nscale=10, bump=0.8),
    "canvas": mat_simple("canvas", (0.24, 0.26, 0.15), 0.95, noise_amt=0.35, nscale=5, bump=0.4),
    "building": mat_building(),
    "street": mat_street(),
    "rooftiles": mat_rooftiles(),
    "rail": mat_simple("rail", (0.12, 0.12, 0.12), 0.4, 0.8, noise_amt=0.2),
    "slab": mat_simple("slab", (0.6, 0.58, 0.54), 0.8, noise_amt=0.35, nscale=4),
    "plastic_black": mat_simple("trashbag", (0.012, 0.012, 0.014), 0.25, noise_amt=0.3, nscale=8, bump=0.6),
    "paper": mat_simple("paper", (0.62, 0.6, 0.55), 0.9, noise_amt=0.5, nscale=3),
    "rubble": mat_simple("rubble", (0.4, 0.38, 0.35), 0.9, noise_amt=0.6, nscale=10, bump=1.0),
    "roofwhite": mat_simple("roofwhite", (0.75, 0.75, 0.72), 0.5),
    "tank_blue": mat_simple("tankblue", (0.1, 0.2, 0.45), 0.4),
    "solar": mat_simple("solar", (0.02, 0.04, 0.1), 0.15, 0.3, noise_amt=0.0),
    "mosque": mat_stone("mosquestone", (0.62, 0.55, 0.44), (0.56, 0.5, 0.4), 2.0),
    "lead": mat_simple("lead", (0.36, 0.38, 0.4), 0.55, 0.6, noise_amt=0.3),
    "stone_small": mat_simple("stonesmall", (0.35, 0.33, 0.3), 0.85),
    "fire": mat_fire(),
    "lamp_glow": mat_emit("lampglow", (1.0, 0.75, 0.45), 0.0, 25.0),
    "lantern": mat_emit("lanternglow", (1.0, 0.72, 0.4), 0.3, 20.0),
    "yellow_gen": mat_simple("gen", (0.75, 0.55, 0.05), 0.5, 0.2),
}


# ------------------------------------------------------------------ geometri yardımcıları
def mesh_from(name, verts, faces, mat, coll=None, smooth=False, mats=None, face_mats=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for m in (mats or [mat]):
        me.materials.append(m)
    if face_mats:
        for poly, mi in zip(me.polygons, face_mats):
            poly.material_index = mi
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    return new_obj(name, me, coll or props_coll)


def box(name, cx, cy, z0, sx, sy, sz, rot, mat, coll=None, bevel=0.0):
    """Godot px cinsinden merkez/boyut, rot radyan (Godot açısı)."""
    hx, hy = sx * 0.5, sy * 0.5
    cs, sn = math.cos(rot), math.sin(rot)
    vs = []
    for z in (z0, z0 + sz):
        for lx, ly in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
            x = cx + lx * cs - ly * sn
            y = cy + lx * sn + ly * cs
            vs.append(tuple(g2b(x, y, z)))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh_from(name, vs, faces, mat, coll)
    if bevel > 0:
        md = o.modifiers.new("bv", "BEVEL"); md.width = bevel; md.segments = 2
    return o


def cylinder(name, cx, cy, z0, r, h, mat, verts=16, coll=None, r_top=None, cap=True):
    r_top = r if r_top is None else r_top
    vs, faces = [], []
    for i in range(verts):
        a = 2 * math.pi * i / verts
        vs.append(tuple(g2b(cx + math.cos(a) * r, cy + math.sin(a) * r, z0)))
        vs.append(tuple(g2b(cx + math.cos(a) * r_top, cy + math.sin(a) * r_top, z0 + h)))
    for i in range(verts):
        j = (i + 1) % verts
        faces.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    if cap:
        faces.append(tuple(2 * i + 1 for i in range(verts)))
        faces.append(tuple(2 * i for i in reversed(range(verts))))
    o = mesh_from(name, vs, faces, mat, coll, smooth=True)
    return o


def annulus(name, r0, r1, z, mat, segs=256, coll=None):
    vs, faces = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        vs.append(tuple(g2b(C[0] + math.cos(a) * r0, C[1] + math.sin(a) * r0, z)))
        vs.append(tuple(g2b(C[0] + math.cos(a) * r1, C[1] + math.sin(a) * r1, z)))
    for i in range(segs):
        j = (i + 1) % segs
        faces.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    return mesh_from(name, vs, faces, mat, coll or ground_coll)


def disk_cyl(name, r, z, mat_top, mat_side, segs=256):
    """Tepe kademesi: üst yüzey + yan istinat duvarı (sokaktan / alt kademeden yukarı)."""
    vs, faces = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        vs.append(tuple(g2b(C[0] + math.cos(a) * r, C[1] + math.sin(a) * r, -2)))
        vs.append(tuple(g2b(C[0] + math.cos(a) * r, C[1] + math.sin(a) * r, z)))
    fm = []
    for i in range(segs):
        j = (i + 1) % segs
        faces.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1)); fm.append(1)
    faces.append(tuple(2 * i + 1 for i in range(segs))); fm.append(0)
    return mesh_from(name, vs, faces, mat_top, ground_coll, mats=[mat_top, mat_side], face_mats=fm)


def strip(name, ax, ay, bx, by, w, z, mat, coll=None):
    dx, dy = bx - ax, by - ay
    l = vlen(dx, dy)
    nx, ny = -dy / l * w * 0.5, dx / l * w * 0.5
    vs = [tuple(g2b(ax + nx, ay + ny, z)), tuple(g2b(bx + nx, by + ny, z)),
          tuple(g2b(bx - nx, by - ny, z)), tuple(g2b(ax - nx, ay - ny, z))]
    return mesh_from(name, vs, [(0, 1, 2, 3)], mat, coll or ground_coll)


# ------------------------------------------------------------------ zemin
EXT = L["EXTENT"]
BIG = 4800.0
mesh_from("city_ground", [tuple(g2b(-BIG, -BIG, 0)), tuple(g2b(BIG, -BIG, 0)), tuple(g2b(BIG, BIG, 0)), tuple(g2b(-BIG, BIG, 0))],
          [(0, 1, 2, 3)], MAT["street"], ground_coll)
annulus("ring_road", L["ROAD_IN"], L["ROAD_OUT"], 0.6, MAT["asphalt"])
annulus("curb_in", L["ROAD_IN"] - 6, L["ROAD_IN"], 2.5, MAT["curb"])
annulus("curb_out", L["ROAD_OUT"], L["ROAD_OUT"] + 6, 2.5, MAT["curb"])
road_mid = (L["ROAD_IN"] + L["ROAD_OUT"]) * 0.5
# şerit çizgileri
for i in range(120):
    if i % 2:
        continue
    a0 = 2 * math.pi * i / 120; a1 = 2 * math.pi * (i + 0.6) / 120
    strip("lane", C[0] + math.cos(a0) * road_mid, C[1] + math.sin(a0) * road_mid,
          C[0] + math.cos(a1) * road_mid, C[1] + math.sin(a1) * road_mid, 3.5, 0.9, MAT["paint"])
for m in L["mevzis"]:
    dx, dy = m["dir"]
    a = (C[0] + dx * (L["ROAD_IN"]), C[1] + dy * (L["ROAD_IN"]))
    b_ = (C[0] + dx * 3200, C[1] + dy * 3200)
    strip("street", a[0], a[1], b_[0], b_[1], L["STREET_W"] - 90, 0.7, MAT["asphalt"])
    for s in (-1, 1):
        ox, oy = -dy * s * (L["STREET_W"] - 90) * 0.5, dx * s * (L["STREET_W"] - 90) * 0.5
        strip("scurb", a[0] + ox, a[1] + oy, b_[0] + ox, b_[1] + oy, 6, 2.5, MAT["curb"])
    d = L["ROAD_OUT"] + 20
    while d < 3200:
        strip("mid", C[0] + dx * d, C[1] + dy * d, C[0] + dx * (d + 60), C[1] + dy * (d + 60), 3.5, 1.0, MAT["paint"])
        d += 120
    # yaya geçidi
    for k in range(-5, 6):
        o = k * 18
        px, py = C[0] + dx * (L["ROAD_OUT"] + 40) - dy * o, C[1] + dy * (L["ROAD_OUT"] + 40) + dx * o
        strip("zebra", px - dx * 30, py - dy * 30, px + dx * 30, py + dy * 30, 9, 1.0, MAT["paint"])

# tepe kademeleri
disk_cyl("terrace", R, H1, MAT["grass"], MAT["wall"])
disk_cyl("top", RI, H2, MAT["grass"], MAT["wall"])
annulus("path", L["PATH_R"] - L["PATH_W"] * 0.5, L["PATH_R"] + L["PATH_W"] * 0.5, H1 + 0.6, MAT["paving"])
# tepe meydanı (cami ve kamp)
plaza_segs = 128
vs = [tuple(g2b(C[0], C[1], H2 + 0.5))]
for i in range(plaza_segs):
    a = 2 * math.pi * i / plaza_segs
    vs.append(tuple(g2b(C[0] + math.cos(a) * (RI - 34), C[1] + math.sin(a) * (RI - 34), H2 + 0.5)))
faces = [(0, 1 + i, 1 + (i + 1) % plaza_segs) for i in range(plaza_segs)]
mesh_from("plaza", vs, faces, MAT["plaza"], ground_coll)
# mevzi girişlerinden yola ve iç merdivenlerden yola bağlantı yolları
for m in L["mevzis"]:
    dx, dy = m["dir"]
    strip("conn", C[0] + dx * (R - 4), C[1] + dy * (R - 4), C[0] + dx * L["PATH_R"], C[1] + dy * L["PATH_R"],
          L["GAP_HALF"] * 2, H1 + 0.7, MAT["paving"])
for ang in L["INNER_STAIRS"]:
    dx, dy = ddir(ang)
    strip("conn2", C[0] + dx * (RI + L["INNER_STAIR"]), C[1] + dy * (RI + L["INNER_STAIR"]),
          C[0] + dx * L["PATH_R"], C[1] + dy * L["PATH_R"], L["INNER_GAP_HALF"] * 2, H1 + 0.7, MAT["paving"])


def stairs(cx, cy, dirx, diry, half, r_from, r_to, z_top, z_bottom, steps):
    """r_from (üst, z_top) → r_to (alt, z_bottom) basamaklar."""
    for k in range(steps):
        t0 = k / steps; t1 = (k + 1) / steps
        ra = r_from + (r_to - r_from) * t0
        rb = r_from + (r_to - r_from) * t1
        z = z_top + (z_bottom - z_top) * t1
        mid = (ra + rb) * 0.5
        box("step", cx + dirx * mid, cy + diry * mid, z_bottom - 1 if z_bottom < z_top else z_top - 1,
            abs(rb - ra) + 0.5, half * 2, z - (z_bottom - 1 if z_bottom < z_top else z_top - 1),
            math.atan2(diry, dirx), MAT["steps"], ground_coll)


for m in L["mevzis"]:
    dx, dy = m["dir"]
    stairs(C[0], C[1], dx, dy, L["GAP_HALF"] + 6, R - 2, R + L["STAIR_OUT"], H1, 0, 10)
for ang in L["INNER_STAIRS"]:
    dx, dy = ddir(ang)
    stairs(C[0], C[1], dx, dy, L["INNER_GAP_HALF"] + 6, RI - 2, RI + L["INNER_STAIR"], H2, H1, 9)

# ------------------------------------------------------------------ engeller
def seg_box(o, z0, h, mat, coll):
    (ax, ay), (bx, by) = o["a"], o["b"]
    l = vlen(bx - ax, by - ay)
    return box(o["kind"], (ax + bx) / 2, (ay + by) / 2, z0, l + 1.0, o["w"], h, math.atan2(by - ay, bx - ax), mat, coll)


wall_parts = []
for o in L["obstacles"]:
    k = o["kind"]
    if k == "wall_outer":
        wall_parts.append(seg_box(o, H1 - 2, 24, MAT["wall"], ground_coll))
    elif k == "wall_inner":
        wall_parts.append(seg_box(o, H2 - 2, 24, MAT["wall"], ground_coll))
    elif k == "stair_side":
        (ax, ay) = o["a"]
        r = vlen(ax - C[0], ay - C[1])
        top = H1 if r > R - 20 else H2
        bottom = 0 if r > R - 20 else H1
        seg_box(o, bottom - 1, top - bottom + 24, MAT["wall"], ground_coll)
# parapetleri tek objede birleştir (render hızı)
if wall_parts:
    bpy.ops.object.select_all(action="DESELECT")
    for w in wall_parts:
        w.select_set(True)
    bpy.context.view_layer.objects.active = wall_parts[0]
    bpy.ops.object.join()


def make_tree(o):
    x, y = o["c"]
    z0 = height_at(x, y)
    rs = random.Random(o.get("seed", 1))
    h = o.get("height", 170.0)
    can = o.get("canopy", 60.0)
    cylinder("trunk", x, y, z0, o["r"] * 0.45, h * 0.6, MAT["bark"], 10, r_top=o["r"] * 0.25)
    green = rs.choice([(0.09, 0.17, 0.04), (0.07, 0.14, 0.05), (0.12, 0.18, 0.05), (0.1, 0.15, 0.07)])
    n = rs.randint(6, 9)
    for i in range(n):
        ang = rs.uniform(0, 2 * math.pi)
        rr = rs.uniform(0.0, can * 0.55)
        bx, by = x + math.cos(ang) * rr, y + math.sin(ang) * rr
        bz = z0 + h * rs.uniform(0.6, 0.85)
        br = can * rs.uniform(0.45, 0.62)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=br * M)
        me = bpy.data.meshes.new("canopy"); bm.to_mesh(me); bm.free()
        me.materials.append(MAT["leaves"])
        for poly in me.polygons:
            poly.use_smooth = True
        ob = new_obj("canopy", me)
        ob.location = g2b(bx, by, bz)
        ob.scale = (1.0, 1.0, rs.uniform(0.7, 0.9))
        ob.color = (*green, 1.0)
        tex = bpy.data.textures.new("cl", "CLOUDS"); tex.noise_scale = rs.uniform(0.35, 0.55)
        md = ob.modifiers.new("disp", "DISPLACE"); md.texture = tex; md.strength = br * M * 0.45; md.mid_level = 0.5


def make_car(o):
    x, y = o["c"]
    sx, sy = o["size"]
    rot = o["rot"]
    z0 = height_at(x, y)
    burning = o.get("burning", False)
    wreck = o.get("wreck", False) or burning
    body_mat = MAT["charred"] if burning else (MAT["carwreck"] if wreck else MAT["carpaint"])
    colr = o.get("color", [0.5, 0.5, 0.5])
    cs, sn = math.cos(rot), math.sin(rot)

    def at(lx, ly):
        return x + lx * cs - ly * sn, y + lx * sn + ly * cs
    body = box("carbody", x, y, z0 + 8, sx, sy, 17, rot, body_mat, bevel=0.22)
    body.modifiers["bv"].segments = 4
    for poly in body.data.polygons:
        poly.use_smooth = True
    body.color = (*colr, 1)
    # kabin: yamuk
    hx0, hx1, hy0, hy1 = sx * 0.28, sx * 0.2, sy * 0.47, sy * 0.38
    cx_off = -sx * 0.04
    vs = []
    for (hx, hy, z) in ((hx0, hy0, z0 + 25), (hx1, hy1, z0 + 38)):
        for lx, ly in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
            px, py = at(lx + cx_off, ly)
            vs.append(tuple(g2b(px, py, z)))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    cab = mesh_from("cabin", vs, faces, body_mat, mats=[body_mat, MAT["glass"]], face_mats=[1, 0, 1, 1, 1, 1])
    cab.color = (*colr, 1)
    md = cab.modifiers.new("bv", "BEVEL"); md.width = 0.12; md.segments = 3
    for lx in (-sx * 0.32, sx * 0.32):
        for ly in (-sy * 0.45, sy * 0.45):
            px, py = at(lx, ly)
            w = cylinder("wheel", px, py, z0, 7.5, 0.1, MAT["tire"], 12)
            w.rotation_euler = (0, 0, 0)
            # tekerlek yan durmalı: yerinde döndür
            w.data.transform(Matrix.Translation(-g2b(px, py, z0)))
            w.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
            w.data.transform(Matrix.Rotation(-rot, 4, "Z"))
            w.location = g2b(px, py, z0 + 7.5)
            w.scale = (1, 1, 1)
            w.data.transform(Matrix.Scale(1.0, 4))
            # kalınlık
            sol = w.modifiers.new("sol", "SOLIDIFY"); sol.thickness = 0.22
    if not burning:
        for ly in (-sy * 0.32, sy * 0.32):
            px, py = at(sx * 0.5, ly)
            box("headlight", px, py, z0 + 17, 2, 7, 4, rot, MAT["roofwhite"])
            px, py = at(-sx * 0.5, ly)
            box("taillight", px, py, z0 + 18, 2, 7, 4, rot, MAT["yellow_gen"] if False else MAT["carwreck"])
    else:
        for i in range(7):
            fx, fy = at(rnd.uniform(-sx * 0.35, sx * 0.35), rnd.uniform(-sy * 0.3, sy * 0.3))
            cylinder("flame", fx, fy, z0 + 30, rnd.uniform(5, 9), rnd.uniform(25, 45), MAT["fire"], 8, r_top=0.5)


BUILD_COLORS = [[0.9, 0.74, 0.46], [0.88, 0.55, 0.4], [0.92, 0.66, 0.38], [0.9, 0.8, 0.45], [0.62, 0.74, 0.58],
                [0.86, 0.84, 0.78], [0.88, 0.6, 0.56], [0.8, 0.66, 0.5], [0.58, 0.66, 0.78], [0.93, 0.86, 0.66]]


BLD_RECTS = []


def make_building(o):
    x, y = o["c"]
    sx, sy = o["size"]
    BLD_RECTS.append((x - sx / 2 - 30, y - sy / 2 - 30, x + sx / 2 + 30, y + sy / 2 + 30))
    floors = o.get("floors", 4)
    h = floors * 72.0 + 10
    rs = random.Random(o.get("seed", 3))
    # bina önü kaldırım
    box("apron", x, y, 0, sx + 56, sy + 56, 2.5, 0.0, MAT["sidewalk"], ground_coll)
    b = box("building", x, y, 0, sx, sy, h, 0.0, MAT["building"])
    colr = rs.choice(BUILD_COLORS)
    b.color = (*colr, 1)
    # kameraya bakan iki cephede balkonlar (+x ve +y yüzleri)
    for face in ("x", "y"):
        length = sy if face == "x" else sx
        n = max(1, int(length / 150))
        for f in range(1, floors):
            for k in range(n):
                if rs.random() < 0.25:
                    continue
                t = (k + 0.5) / n * length - length / 2
                bw, bd = rs.choice([84, 96, 110]), 30
                if face == "x":
                    cx, cy, w, d = x + sx / 2 + bd / 2, y + t, bd, bw
                else:
                    cx, cy, w, d = x + t, y + sy / 2 + bd / 2, bw, bd
                z = f * 72.0
                box("balcony", cx, cy, z, w, d, 5, 0.0, MAT["slab"])
                # korkuluk: dış kenar ve iki yan (ince metal)
                if face == "x":
                    box("rail", cx + bd / 2 - 1, cy, z + 5, 2, d, 22, 0.0, MAT["rail"])
                    box("rail", cx, cy - bw / 2 + 1, z + 5, w, 2, 22, 0.0, MAT["rail"])
                    box("rail", cx, cy + bw / 2 - 1, z + 5, w, 2, 22, 0.0, MAT["rail"])
                else:
                    box("rail", cx, cy + bd / 2 - 1, z + 5, w, 2, 22, 0.0, MAT["rail"])
                    box("rail", cx - bw / 2 + 1, cy, z + 5, 2, d, 22, 0.0, MAT["rail"])
                    box("rail", cx + bw / 2 - 1, cy, z + 5, 2, d, 22, 0.0, MAT["rail"])
                if rs.random() < 0.35:
                    # çamaşır, saksı, çanak anten gibi ufak eşya
                    box("stuff", cx + rs.uniform(-8, 8), cy + rs.uniform(-8, 8), z + 5, 10, 10, rs.uniform(6, 16), 0.0,
                        MAT["roofwhite"] if rs.random() < 0.5 else MAT["crate"])
    if floors <= 3 and rs.random() < 0.7:
        # Anadolu evi: kırma kiremit çatı
        rh = min(sx, sy) * 0.32
        ov = 10.0
        x0, x1, y0, y1 = x - sx / 2 - ov, x + sx / 2 + ov, y - sy / 2 - ov, y + sy / 2 + ov
        if sx >= sy:
            r0, r1 = (x0 + (y1 - y0) / 2, y), (x1 - (y1 - y0) / 2, y)
        else:
            r0, r1 = (x, y0 + (x1 - x0) / 2), (x, y1 - (x1 - x0) / 2)
        vs = [tuple(g2b(x0, y0, h)), tuple(g2b(x1, y0, h)), tuple(g2b(x1, y1, h)), tuple(g2b(x0, y1, h)),
              tuple(g2b(r0[0], r0[1], h + rh)), tuple(g2b(r1[0], r1[1], h + rh))]
        if sx >= sy:
            faces = [(0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4), (1, 2, 5), (3, 2, 1, 0)]
        else:
            faces = [(1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (2, 3, 5), (3, 2, 1, 0)]
        roof = mesh_from("roof", vs, faces, MAT["rooftiles"])
        roof.color = (rs.random(), 0, 0, 1)
        if rs.random() < 0.6:
            box("chimney", x + rs.uniform(-sx * 0.25, sx * 0.25), y + rs.uniform(-sy * 0.2, sy * 0.2), h, 12, 12, rh + 20, 0.0, MAT["cap"])
        return
    # düz çatı: parapet
    for (cx, cy, w, d) in ((x, y - sy / 2 + 3, sx, 6), (x, y + sy / 2 - 3, sx, 6), (x - sx / 2 + 3, y, 6, sy), (x + sx / 2 - 3, y, 6, sy)):
        box("parapet", cx, cy, h, w, d, 14, 0, MAT["cap"])
    # çatıdaki güneş enerjili su ısıtıcıları, depolar, klimalar
    for i in range(rs.randint(2, 5)):
        px = x + rs.uniform(-sx * 0.35, sx * 0.35); py = y + rs.uniform(-sy * 0.35, sy * 0.35)
        kind = rs.random()
        if kind < 0.45:
            panel = box("solar", px, py, h + 10, 26, 48, 2, 0.0, MAT["solar"])
            panel.rotation_euler = (0, 0, 0)
            panel.data.transform(Matrix.Translation(-g2b(px, py, h + 10)))
            panel.data.transform(Matrix.Rotation(math.radians(-35), 4, "Y"))
            panel.location = g2b(px, py, h + 18)
            tank = cylinder("tank", px + 20, py - 24, h + 30, 6, 1, MAT["roofwhite"], 12)
            tank.data.transform(Matrix.Translation(-g2b(px + 20, py - 24, h + 30)))
            tank.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
            tank.location = g2b(px + 20, py, h + 30)
            tank.scale = (1, 48 / 1.0, 1)
        elif kind < 0.7:
            cylinder("watertank", px, py, h, 14, 30, MAT["tank_blue"] if rs.random() < 0.5 else MAT["roofwhite"], 14)
        else:
            box("ac", px, py, h, 22, 16, 18, 0, MAT["roofwhite"])
    if rs.random() < 0.5:
        cylinder("antenna", x + sx * 0.3, y - sy * 0.3, h, 1.2, 60, MAT["metal"], 6)


LIT_LAMPS = [tuple(lt["p"]) for lt in L["lights"] if lt["kind"] in ("lamp", "streetlamp")]


def make_lamp(o):
    x, y = o["c"]
    lit = any(abs(px - x) < 1 and abs(py - y) < 1 for px, py in LIT_LAMPS)
    glow = MAT["lamp_glow"] if lit else MAT["glass"]
    z0 = height_at(x, y)
    hh = o.get("height", 120.0)
    cylinder("pole", x, y, z0, o["r"] * 0.7, hh, MAT["metal"], 8)
    big = hh > 150
    if big:
        dx, dy = x - C[0], y - C[1]; l = vlen(dx, dy); dx /= l; dy /= l
        hx, hy = x - dx * 30, y - dy * 30
        box("arm", (x + hx) / 2, (y + hy) / 2, z0 + hh - 3, 30, 3, 3, math.atan2(dy, dx), MAT["metal"])
        box("lamphead", hx, hy, z0 + hh - 8, 16, 8, 5, math.atan2(dy, dx), glow)
    else:
        cylinder("lampglobe", x, y, z0 + hh, 6, 10, glow, 10)


for o in L["obstacles"]:
    k = o["kind"]
    if k == "tree":
        make_tree(o)
    elif k == "car":
        make_car(o)
    elif k == "building":
        make_building(o)
    elif k == "lamp":
        make_lamp(o)
    elif k == "bench":
        x, y = o["c"]; z0 = height_at(x, y)
        box("bench_seat", x, y, z0 + 10, o["size"][0], o["size"][1], 2.5, o["rot"], MAT["wood"])
        sx = o["size"][0]
        for s in (-0.4, 0.4):
            lx, ly = x + math.cos(o["rot"]) * sx * s, y + math.sin(o["rot"]) * sx * s
            box("bench_leg", lx, ly, z0, 3, o["size"][1], 10, o["rot"], MAT["metal"])
        bx, by = x - math.sin(o["rot"]) * o["size"][1] * 0.5, y + math.cos(o["rot"]) * o["size"][1] * 0.5
        box("bench_back", bx, by, z0 + 12, o["size"][0], 2, 10, o["rot"], MAT["wood"])
    elif k == "bin":
        x, y = o["c"]
        cylinder("bin", x, y, height_at(x, y), o["r"], 20, MAT["green_metal"], 12)
    elif k == "dumpster":
        x, y = o["c"]
        box("dumpster", x, y, 0, o["size"][0], o["size"][1], 30, o["rot"], MAT["green_metal"], bevel=0.04)
    elif k == "crate":
        x, y = o["c"]; z0 = height_at(x, y)
        box("crate", x, y, z0, o["size"][0], o["size"][1], o["size"][0] * 0.8, o["rot"], MAT["crate"], bevel=0.02)
    elif k == "generator":
        x, y = o["c"]; z0 = height_at(x, y)
        box("generator", x, y, z0, o["size"][0], o["size"][1], 20, o["rot"], MAT["yellow_gen"], bevel=0.03)
    elif k == "tent":
        x, y = o["c"]; z0 = height_at(x, y)
        sx, sy = o["size"]; rot = o["rot"]; cs, sn = math.cos(rot), math.sin(rot)

        def at(lx, ly, z):
            return tuple(g2b(x + lx * cs - ly * sn, y + lx * sn + ly * cs, z0 + z))
        hx, hy = sx / 2, sy / 2
        vs = [at(-hx, -hy, 0), at(hx, -hy, 0), at(hx, hy, 0), at(-hx, hy, 0),
              at(-hx, -hy * 0.9, 14), at(hx, -hy * 0.9, 14), at(hx, hy * 0.9, 14), at(-hx, hy * 0.9, 14),
              at(-hx * 0.97, 0, 54), at(hx * 0.97, 0, 54)]
        faces = [(0, 1, 5, 4), (4, 5, 9, 8), (3, 7, 6, 2), (7, 8, 9, 6), (0, 4, 8, 7, 3), (1, 2, 6, 9, 5)]
        mesh_from("tent", vs, faces, MAT["canvas"])
    elif k == "campfire":
        x, y = o["c"]; z0 = height_at(x, y)
        for i in range(10):
            a = 2 * math.pi * i / 10
            cylinder("stone", x + math.cos(a) * o["r"], y + math.sin(a) * o["r"], z0, 4.5, 5, MAT["stone_small"], 8)
        for i in range(3):
            a = i * 2.1
            box("log", x, y, z0 + 2, 26, 4, 4, a, MAT["wood"])
        for i in range(5):
            cylinder("flame", x + rnd.uniform(-5, 5), y + rnd.uniform(-5, 5), z0 + 3, rnd.uniform(4, 7), rnd.uniform(14, 26), MAT["fire"], 8, r_top=0.5)
    elif k == "mosque":
        x, y = o["c"]; sx, sy = o["size"]; rot = o["rot"]
        box("mosque", x, y, H2, sx, sy, 130, rot, MAT["mosque"])
        box("mosque_cap", x, y, H2 + 130, sx + 6, sy + 6, 6, rot, MAT["cap"])
        for k2, (lx, r) in enumerate(((-50, 34), (20, 44))):
            px, py = x + lx * math.cos(rot), y + lx * math.sin(rot)
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=r * M)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.001], context="VERTS")
            me = bpy.data.meshes.new("dome"); bm.to_mesh(me); bm.free()
            me.materials.append(MAT["lead"])
            for poly in me.polygons:
                poly.use_smooth = True
            ob = new_obj("dome", me); ob.location = g2b(px, py, H2 + 136)
            cylinder("drum", px, py, H2 + 130, r + 2, 8, MAT["mosque"], 24)
        # kemerli kapı ve pencereler: koyu girintiler
        for lx in range(-80, 90, 32):
            for ly in (-sy / 2 - 0.5, sy / 2 + 0.5):
                px = x + lx * math.cos(rot) - ly * math.sin(rot)
                py = y + lx * math.sin(rot) + ly * math.cos(rot)
                box("mwin", px, py, H2 + 50, 12, 2, 34, rot, MAT["glass"])
    elif k == "minaret":
        x, y = o["c"]
        cylinder("minaret", x, y, H2, o["r"], 290, MAT["mosque"], 16, r_top=o["r"] * 0.85)
        cylinder("sherefe", x, y, H2 + 230, o["r"] + 8, 8, MAT["cap"], 16)
        cylinder("cone", x, y, H2 + 290, o["r"] * 0.9, 50, MAT["lead"], 16, r_top=0.3)

# görüntünün köşelerini dolduran uzak şehir blokları (oyun alanı dışında)
brs = random.Random(99)
x = -2700.0
while x < 2700:
    y = -2700.0
    bw = brs.uniform(250, 380)
    while y < 2700:
        sz = (bw - brs.uniform(10, 40), brs.uniform(220, 360))
        cx, cy = x + sz[0] / 2, y + sz[1] / 2
        inside = abs(cx) < EXT + 200 and abs(cy) < EXT + 200
        on_street = False
        for m in L["mevzis"]:
            dx, dy = m["dir"]
            for qx, qy in ((cx, cy), (cx - sz[0] / 2, cy - sz[1] / 2), (cx + sz[0] / 2, cy + sz[1] / 2),
                           (cx + sz[0] / 2, cy - sz[1] / 2), (cx - sz[0] / 2, cy + sz[1] / 2)):
                t = max(0.0, (qx - C[0]) * dx + (qy - C[1]) * dy)
                px, py = C[0] + dx * t, C[1] + dy * t
                if vlen(qx - px, qy - py) < L["STREET_W"] * 0.5 + 30:
                    on_street = True
        if not inside and not on_street:
            near_viewer = (cx + cy) * A > 300
            make_building({"c": [cx, cy], "size": sz, "floors": brs.randint(1, 2) if near_viewer else brs.randint(3, 7), "seed": brs.randint(0, 9999),
                           "color": brs.choice([[0.86, 0.8, 0.68], [0.78, 0.74, 0.66], [0.82, 0.7, 0.58], [0.72, 0.7, 0.66], [0.88, 0.84, 0.76]])})
        y += sz[1] + brs.uniform(60, 110)
    x += bw + brs.uniform(70, 120)

# sokaklarda terk edilmiş şehir: çöp torbaları, kâğıtlar, moloz, lastikler (yürümeyi engellemeyen ufak şeyler)
lrs = random.Random(1234)
OBST = [o for o in L["obstacles"] if o["kind"] in ("car", "dumpster", "tree", "lamp", "bin", "bench")]


def free_spot(x, y):
    if vlen(x - C[0], y - C[1]) < R + 20:
        return False
    for (x0, y0, x1, y1) in BLD_RECTS:
        if x0 + 25 < x < x1 - 25 and y0 + 25 < y < y1 - 25:
            return False
    return True


def litter_near_wall(n):
    """Bina diplerine yığılmış çöp torbaları."""
    out = []
    for _ in range(n):
        x0, y0, x1, y1 = lrs.choice(BLD_RECTS)
        side = lrs.randint(0, 3)
        if side == 0:
            x, y = lrs.uniform(x0, x1), y0 + 22
        elif side == 1:
            x, y = lrs.uniform(x0, x1), y1 - 22
        elif side == 2:
            x, y = x0 + 22, lrs.uniform(y0, y1)
        else:
            x, y = x1 - 22, lrs.uniform(y0, y1)
        out.append((x, y))
    return out


for (x, y) in litter_near_wall(260):
    for k in range(lrs.randint(1, 4)):
        bx, by = x + lrs.uniform(-12, 12), y + lrs.uniform(-12, 12)
        z0 = height_at(bx, by)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        me = bpy.data.meshes.new("bag"); bm.to_mesh(me); bm.free()
        me.materials.append(MAT["plastic_black"])
        for poly in me.polygons:
            poly.use_smooth = True
        ob = new_obj("bag", me)
        r = lrs.uniform(6, 9)
        ob.scale = (r * M, r * M * lrs.uniform(0.7, 1.0), r * M * lrs.uniform(0.55, 0.8))
        ob.location = g2b(bx, by, z0 + r * 0.5)
        ob.rotation_euler = (0, 0, lrs.uniform(0, 6.28))
for i in range(1400):
    x, y = lrs.uniform(-2600, 2600), lrs.uniform(-2600, 2600)
    if not free_spot(x, y):
        continue
    z0 = height_at(x, y)
    kind = lrs.random()
    if kind < 0.72:
        w, d = lrs.uniform(3, 8), lrs.uniform(3, 6)
        pa = box("paper", x, y, z0 + 0.8, w, d, 0.2, lrs.uniform(0, 3.14), MAT["paper"], ground_coll)
    elif kind < 0.9:
        for k in range(lrs.randint(2, 6)):
            box("rubble", x + lrs.uniform(-14, 14), y + lrs.uniform(-14, 14), z0, lrs.uniform(3, 8), lrs.uniform(3, 8),
                lrs.uniform(2, 5), lrs.uniform(0, 3.14), MAT["rubble"])
    else:
        t = cylinder("tire", x, y, z0, 7.5, 5, MAT["tire"], 14)
# ------------------------------------------------------------------ ışıklar
sun_data = bpy.data.lights.new("sun", "SUN")
sun = link(bpy.data.objects.new("sun", sun_data))
# güneş ekranın sol üstünden: gölgeler sağ alta düşer
u_hat = Vector((A, A, 0)); v_hat = Vector((A, -A, 0))
sun_dir = (-0.75 * u_hat - 0.66 * v_hat).normalized()     # ışığın geldiği yatay yön
sun_el = math.radians(42)
to_sun = Vector((sun_dir.x * math.cos(sun_el), sun_dir.y * math.cos(sun_el), math.sin(sun_el)))
sun.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()
world = bpy.data.worlds.new("world"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes
sky = wn.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_disc = False
sky.sun_elevation = sun_el; sky.sun_rotation = math.atan2(to_sun.y, to_sun.x) - math.pi / 2
bg = wn["Background"]
world.node_tree.links.new(sky.outputs[0], bg.inputs["Color"])

night_lights = []
for lt in L["lights"]:
    x, y = lt["p"]
    ld = bpy.data.lights.new("pl", "POINT")
    ld.color = lt["color"]
    kind = lt["kind"]
    ld.energy = {"streetlamp": 900, "lamp": 260, "lantern": 220, "fire": 1500, "floodlight": 500}.get(kind, 300) * lt["energy"] / max(lt["energy"], 1e-3) * (lt["energy"] if kind in ("fire",) else 1)
    ld.shadow_soft_size = 0.15 if kind != "fire" else 0.5
    ob = link(bpy.data.objects.new("pl", ld), night_coll)
    if kind == "streetlamp":
        dx, dy = x - C[0], y - C[1]; l = vlen(dx, dy)
        x, y = x - dx / l * 30, y - dy / l * 30
    ob.location = g2b(x, y, lt["z"] - 12)
    night_lights.append(ob)


def set_day():
    sun.data.energy = 4.6
    sun.data.color = (1.0, 0.86, 0.7)
    sun.data.angle = math.radians(1.5)
    bg.inputs["Strength"].default_value = 0.16
    sc.view_settings.exposure = -1.5
    world.node_tree.links.new(sky.outputs[0], bg.inputs["Color"])
    for inp, d, n in NIGHT_EMIT:
        inp.default_value = d
    for ob in night_lights:
        ob.hide_render = True


def set_night():
    sc.view_settings.exposure = 0.0
    sun.data.energy = 0.035
    sun.data.color = (0.5, 0.62, 1.0)
    sun.data.angle = math.radians(1.0)
    for l in list(bg.inputs["Color"].links):
        world.node_tree.links.remove(l)
    bg.inputs["Color"].default_value = (0.006, 0.009, 0.02, 1)
    bg.inputs["Strength"].default_value = 1.0
    for inp, d, n in NIGHT_EMIT:
        inp.default_value = n
    for ob in night_lights:
        ob.hide_render = False


# ------------------------------------------------------------------ kamera
cam_x = Vector((A, A, 0))
cam_z = Vector((CE * A, -CE * A, SE))      # kameradan sahneye bakışın tersi
cam_y = cam_z.cross(cam_x)
SX0, SX1 = -1840.0, 1840.0
SY0, SY1 = -1500.0, 1080.0
W_PX = SX1 - SX0
H_PX = SY1 - SY0
scx, scy = (SX0 + SX1) / 2, (SY0 + SY1) / 2
uu, vv = scx, scy / SE
gx, gy = (uu + vv) * A, (vv - uu) * A
cam_data = bpy.data.cameras.new("cam"); cam_data.type = "ORTHO"
cam_data.sensor_fit = "HORIZONTAL"; cam_data.ortho_scale = W_PX * M
cam_data.clip_start = 0.1; cam_data.clip_end = 1000
cam = link(bpy.data.objects.new("cam", cam_data))
rotm = Matrix((cam_x, cam_y, cam_z)).transposed()
cam.matrix_world = Matrix.Translation(g2b(gx, gy, 0) + cam_z * 300.0) @ rotm.to_4x4()
sc.camera = cam
sc.render.resolution_x = int(W_PX * args.scale)
sc.render.resolution_y = int(H_PX * args.scale)
sc.render.resolution_percentage = 100
if args.crop:
    x0, y0, x1, y1 = [float(v) for v in args.crop.split(",")]
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x = x0, x1
    sc.render.border_min_y, sc.render.border_max_y = 1 - y1, 1 - y0

# derinlik: oyundaki formülün aynısı (px): depth = -(cos e * (x+y)/sqrt2 + sin e * z)
DMIN, DMAX = -2400.0, 2400.0
os.makedirs(args.out, exist_ok=True)
info = {"elev_deg": 35.0, "sx0": SX0, "sy0": SY0, "width": W_PX, "height": H_PX, "scale": args.scale,
        "dmin": DMIN, "dmax": DMAX, "px_per_m": PX}
json.dump(info, open(os.path.join(args.out, "iso.json"), "w"), indent=1)


def render(path, samples):
    sc.cycles.samples = samples
    sc.render.filepath = path
    t = time.time()
    print("RENDER START", os.path.basename(path), samples, flush=True)
    bpy.ops.render.render(write_still=True)
    print("RENDER", os.path.basename(path), "%.1fs" % (time.time() - t), flush=True)


def depth_material():
    b = MB("depthcode")
    p = b.pos()
    k = (-CE * A * PX / (DMAX - DMIN), CE * A * PX / (DMAX - DMIN), -SE * PX / (DMAX - DMIN))
    dot = b.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    b.link(p, dot.inputs[0]); dot.inputs[1].default_value = k
    val = b.math("ADD", dot.outputs["Value"], -DMIN / (DMAX - DMIN))
    em = b.node("ShaderNodeEmission")
    comb = b.node("ShaderNodeCombineXYZ")
    b.link(val, comb.inputs[0]); b.link(val, comb.inputs[1]); b.link(val, comb.inputs[2])
    b.link(comb.outputs[0], em.inputs["Color"])
    b.link(em.outputs[0], b.out.inputs["Surface"])
    return b.mat


def write_png16(path, arr):
    """arr: 0..1 float (H, W). R=yüksek bayt, G=düşük bayt, B=0."""
    v = np.clip(np.round(arr * 65535.0), 0, 65535).astype(np.uint32)
    hi = (v >> 8).astype(np.uint8); lo = (v & 255).astype(np.uint8)
    h, w = arr.shape
    rgb = np.zeros((h, w, 3), np.uint8); rgb[..., 0] = hi; rgb[..., 1] = lo
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    open(path, "wb").write(png)


def render_depth(name, hide_props):
    vl = sc.view_layers[0]
    vl.material_override = depth_material()
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    sc.cycles.use_denoising = False
    sc.cycles.filter_width = 0.01
    sc.render.film_transparent = False
    old_world = sc.world
    wb = bpy.data.worlds.new("black"); wb.use_nodes = True; wb.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
    sc.world = wb
    hidden = []
    if hide_props:
        for ob in props_coll.all_objects:
            if ob is not None and not ob.hide_render:
                ob.hide_render = True; hidden.append(ob)
    for ob in night_coll.all_objects:
        if ob is not None:
            ob.hide_render = True
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_depth = "32"
    exr = os.path.join(args.out, name + ".exr")
    render(exr, 1)
    img = bpy.data.images.load(exr)
    px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(px)
    arr = px.reshape(img.size[1], img.size[0], 4)[::-1, :, 0]
    write_png16(os.path.join(args.out, name + ".png"), arr)
    os.remove(exr)
    for ob in hidden:
        ob.hide_render = False
    vl.material_override = None
    sc.world = old_world
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.cycles.use_denoising = True
    sc.cycles.filter_width = 1.5
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"


only = args.only.split(",")
sc.render.image_settings.file_format = "PNG"
if "day" in only:
    set_day(); render(os.path.join(args.out, "day.png"), args.samples)
if "night" in only:
    set_night(); render(os.path.join(args.out, "night.png"), args.samples)
if "depth" in only:
    render_depth("depth", False)
    render_depth("ground", True)
print("DONE", flush=True)
